"""Pilotage du Sphero RVR (RV-6E7B) en Bluetooth, dans un thread à part pour ne pas bloquer la caméra.
Protocole repris de la page HTML de pilotage (Sphero API v2).
"""
import asyncio, threading, time
from bleak import BleakScanner, BleakClient

NAME = "RV-6E7B"  # nom Bluetooth du rover (écrit sous le rover / dans l'appli Sphero)
API = "00010002-574f-4f20-5370-6865726f2121"
ANTIDOS = "00020005-574f-4f20-5370-6865726f2121"
SPIN_SPEED = 84  # vitesse de rotation (0-255)
SPEED = 120  # vitesse avant / arrière (0-255), comme la page web
# (roue gauche, vitesse, roue droite, vitesse) ; 1 = en avant, 2 = en arrière
MOVES = {"TOURNE": (1, SPIN_SPEED, 2, SPIN_SPEED), "AVANCE": (1, SPEED, 1, SPEED), "RECULE": (2, SPEED, 2, SPEED)}
ROTATION = "ROTATION"  # rover.move pendant un virage d'un angle précis (voir Rover.tourner, utilisé par la voix)

_seq = 0


def packet(target, did, cid, data=()):
    global _seq
    body = [0x3A, target, 0x01, did, cid, _seq & 0xFF, *data]
    _seq += 1
    body.append(~sum(body) & 0xFF)
    out = [0x8D]
    for b in body:
        out += {0xAB: [0xAB, 0x23], 0x8D: [0xAB, 0x05], 0xD8: [0xAB, 0x50]}.get(b, [b])
    out.append(0xD8)
    return bytes(out)


def motors(lmode, lspeed, rmode, rspeed):  # mode 0 arrêt, 1 avant, 2 arrière
    return packet(0x12, 0x16, 0x01, [lmode, lspeed, rmode, rspeed])


def reset_yaw():  # la direction actuelle du rover devient le cap 0
    return packet(0x12, 0x16, 0x06)


def drive_with_heading(speed, heading, flags=0):
    """Le RVR se tourne vers le cap `heading` (0-359 degrés, dans le sens des aiguilles d'une montre),
    grâce à son capteur d'orientation. Vitesse 0 = il tourne sur place sans avancer."""
    return packet(0x12, 0x16, 0x07, [speed, (heading >> 8) & 0xFF, heading & 0xFF, flags])


class Rover:
    """rover.move = "TOURNE" / "AVANCE" / "RECULE" / "STOP", ou un ordre moteurs (lmode, lspeed, rmode, rspeed).
    Réglé depuis la boucle caméra ; le thread envoie les ordres.
    rover.tourner(angle) : tourne sur place d'un angle précis (pour la voix)."""

    def __init__(self):
        self.move = "STOP"
        self.connected = False
        self.cap, self.nouveau_virage, self.fin_virage = 0, False, 0.0
        threading.Thread(target=lambda: asyncio.run(self._run()), daemon=True).start()

    def tourner(self, angle):
        """Tourne sur place de `angle` degrés : positif = à droite, négatif = à gauche.
        Repasse tout seul à STOP une fois le virage fini (le temps est calculé d'après l'angle)."""
        self.cap = round(angle) % 360           # ex. -45 (gauche) -> cap 315
        self.fin_virage = time.time() + 0.8 + abs(angle) / 90 * 0.8
        self.nouveau_virage = True
        self.move = ROTATION

    def reprendre_virage(self, secondes):
        """Finit un virage interrompu (par un STOP) : vise le même cap, sans recaler la direction de départ."""
        self.fin_virage = time.time() + secondes
        self.nouveau_virage = False
        self.move = ROTATION

    async def _run(self):
        while True:  # reconnexion automatique si le rover se déconnecte
            try:
                await self._session()
            except Exception as e:
                print("Rover :", e, "-> nouvel essai dans 3 s", flush=True)
            self.connected = False
            await asyncio.sleep(3)

    async def _session(self):
        print(f"Rover : recherche de {NAME}...", flush=True)
        dev = await BleakScanner.find_device_by_name(NAME, timeout=10)
        if not dev:
            raise RuntimeError(f"{NAME} introuvable (allumé ? pas connecté ailleurs, ex. la page web ?)")
        async with BleakClient(dev) as c:
            try:  # déverrouillage nécessaire sur certains firmwares
                await c.write_gatt_char(ANTIDOS, b"usetheforce...band")
            except Exception:
                pass
            await c.start_notify(API, lambda *_: None)
            await c.write_gatt_char(API, packet(0x11, 0x13, 0x0D))  # réveil
            self.connected = True
            print("Rover : connecté", flush=True)
            was_moving = False
            while c.is_connected:
                if self.move == ROTATION:  # virage d'un angle précis
                    if self.nouveau_virage:  # la direction de départ devient le cap 0, puis on vise le nouveau cap
                        self.nouveau_virage = False
                        await c.write_gatt_char(API, reset_yaw())
                    await c.write_gatt_char(API, drive_with_heading(0, self.cap))
                    if time.time() > self.fin_virage:
                        self.move = "STOP"
                    was_moving = True
                    await asyncio.sleep(0.15)
                    continue
                m = self.move if isinstance(self.move, tuple) else MOVES.get(self.move)  # tuple = ordre moteurs direct (volant)
                if m:  # le RVR coupe ses moteurs s'il ne reçoit rien : on renvoie toutes les 150 ms
                    await c.write_gatt_char(API, motors(*m))
                elif was_moving:
                    await c.write_gatt_char(API, motors(0, 0, 0, 0))
                was_moving = bool(m)
                await asyncio.sleep(0.15)


if __name__ == "__main__":  # test sans caméra : tourne 2 s puis s'arrête
    r = Rover()
    while not r.connected:
        time.sleep(0.2)
    r.move = "TOURNE"
    time.sleep(2)
    r.move = "STOP"
    time.sleep(0.5)
