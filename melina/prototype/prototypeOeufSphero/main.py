# Deux Sphero BOLT : le 1er avance, le 2e recule.
# On secoue un robot pour lancer le compte à rebours.
# ESP32 + MicroPython (Thonny). Pour arrêter : Ctrl+C dans la console.

import bluetooth
import struct
import time
from micropython import const

# ------------------------------------------------------------ Réglages
NAMES = ["SB-1219", "SB-2020"]   # <-- remplace SB-XXXX par le nom de ton 2e BOLT

# Comment ils roulent : choisis UN mode
MODE = "temps"                # "infini", "temps" ou "distance"
DUREE_S = 1                    # utilisé si MODE = "temps"
DISTANCE_CM = 30                 # utilisé si MODE = "distance"
FREINAGE_CM = 0                  # s'ils vont trop loin : mets ici les cm en trop
SECURITE_S = 10                  # mode distance : arrêt forcé après ce temps (mur, blocage)

SENS = ["avance", "recule"]      # sens du 1er robot, puis du 2e
CAP_DEPART = 0                   # direction commune : 0 = nord, 90 = est, 180 = sud, 270 = ouest
CORRECTION = [0, 0]              # degrés à ajouter pour chaque robot (+ = vers la droite)
SPEED = 255                       # vitesse, de 0 à 255
COUNTDOWN_S = 5                  # compte à rebours après la secousse
SHAKE_BOTH = False               # True = il faut secouer les deux robots
GYRO_THRESHOLD = 300             # force minimale d'un mouvement (à ajuster avec "pic")
SHAKE_COUNT = 3                  # nombre de mesures fortes nécessaires...
SHAKE_WINDOW_MS = 1000           # ...pendant cette durée
COLORS = [(0, 255, 0), (0, 0, 255)]   # 1er robot en vert, 2e en bleu

# ------------------------------------------------------------ Constantes BLE
_IRQ_SCAN_RESULT = const(5)
_IRQ_SCAN_DONE = const(6)
_IRQ_PERIPHERAL_CONNECT = const(7)
_IRQ_PERIPHERAL_DISCONNECT = const(8)
_IRQ_GATTC_CHARACTERISTIC_RESULT = const(11)
_IRQ_GATTC_CHARACTERISTIC_DONE = const(12)
_IRQ_GATTC_DESCRIPTOR_RESULT = const(13)
_IRQ_GATTC_DESCRIPTOR_DONE = const(14)
_IRQ_GATTC_WRITE_DONE = const(17)
_IRQ_GATTC_NOTIFY = const(18)

UUID_API = bluetooth.UUID("00010002-574f-4f20-5370-6865726f2121")
UUID_DFU_CTRL = bluetooth.UUID("00020002-574f-4f20-5370-6865726f2121")
UUID_ANTIDOS = bluetooth.UUID("00020005-574f-4f20-5370-6865726f2121")
UUID_CCCD = bluetooth.UUID(0x2902)

PRIMARY = const(0x11)            # processeur Nordic (alimentation)
SECONDARY = const(0x12)          # processeur ST (LEDs, moteurs, capteurs)
GYRO_MASK = const(0x3800000)     # gyroscope X + Y + Z
POSITION_MASK = const(0x60)      # position X + Y


def adv_name(adv):
    i = 0
    while i + 1 < len(adv):
        n = adv[i]
        if n == 0:
            break
        if adv[i + 1] in (0x08, 0x09):
            try:
                return bytes(adv[i + 2:i + 1 + n]).decode()
            except Exception:
                return None
        i += 1 + n
    return None


def wait(cond, timeout, what):
    t0 = time.ticks_ms()
    while not cond():
        if time.ticks_diff(time.ticks_ms(), t0) > timeout:
            raise OSError("délai dépassé : " + what)
        time.sleep_ms(10)


# ------------------------------------------------------------ Bluetooth (partagé)
class Radio:
    """L'ESP32 n'a qu'un seul Bluetooth : il trie les événements entre les robots."""

    def __init__(self):
        self.found = {}          # nom -> (type d'adresse, adresse)
        self.robots = []
        self.scan_done = False
        self.ble = bluetooth.BLE()
        self.ble.active(True)
        self.ble.irq(self._irq)

    def _irq(self, event, data):
        if event == _IRQ_SCAN_RESULT:
            name = adv_name(data[4])
            if name and name.startswith("SB-") and name not in self.found:
                self.found[name] = (data[0], bytes(data[1]))
        elif event == _IRQ_SCAN_DONE:
            self.scan_done = True
        elif event == _IRQ_PERIPHERAL_CONNECT:
            addr = bytes(data[2])
            for r in self.robots:
                if r.addr == addr:
                    r.conn = data[0]
        else:
            for r in self.robots:
                if r.conn is not None and r.conn == data[0]:
                    r.on_event(event, data)

    def scan(self, names):
        print("Recherche de", " et ".join(names), "...")
        self.found = {}
        self.scan_done = False
        self.ble.gap_scan(15000, 30000, 30000, True)
        while not self.scan_done and not all(n in self.found for n in names):
            time.sleep_ms(50)
        if not self.scan_done:
            self.ble.gap_scan(None)
            time.sleep_ms(200)
        missing = [n for n in names if n not in self.found]
        if missing:
            print("Introuvable :", ", ".join(missing))
            print("BOLT détectés autour de toi :", ", ".join(self.found) or "aucun")
            return False
        return True


# ------------------------------------------------------------ Un robot
class Sphero:
    def __init__(self, radio, name, color):
        self.radio = radio
        self.ble = radio.ble
        self.name = name
        self.color = color
        self.addr_type, self.addr = radio.found[name]
        self.seq = 0
        self._clear()
        radio.robots.append(self)

    def _clear(self):
        self.conn = None
        self.chars = []
        self.cccds = []
        self.done = False
        self.write_ok = True
        self.write_status = 0
        self.api = None
        self.north = None         # angle du nord donné par la boussole
        self.north_ok = True
        self.chunks = []
        self.buf = bytearray()

    def on_event(self, event, data):
        if event == _IRQ_PERIPHERAL_DISCONNECT:
            self.conn = None
        elif event == _IRQ_GATTC_CHARACTERISTIC_RESULT:
            self.chars.append((data[2], bluetooth.UUID(data[4])))
        elif event == _IRQ_GATTC_DESCRIPTOR_RESULT:
            if bluetooth.UUID(data[2]) == UUID_CCCD:
                self.cccds.append(data[1])
        elif event in (_IRQ_GATTC_CHARACTERISTIC_DONE, _IRQ_GATTC_DESCRIPTOR_DONE):
            self.done = True
        elif event == _IRQ_GATTC_WRITE_DONE:
            self.write_status = data[2]
            self.write_ok = True
        elif event == _IRQ_GATTC_NOTIFY:
            self.chunks.append(bytes(data[2]))

    # -------- connexion
    def connect(self):
        for attempt in range(3):
            try:
                self._connect()
                print(self.name, "connecté")
                return
            except OSError as e:
                print(self.name, ": essai", attempt + 1, "raté (", e, ")")
                self.disconnect()
                time.sleep(2)
        raise OSError("impossible de connecter " + self.name)

    def _connect(self):
        self._clear()
        self.ble.gap_connect(self.addr_type, self.addr)
        wait(lambda: self.conn is not None, 8000, "connexion")
        self.done = False
        self.ble.gattc_discover_characteristics(self.conn, 1, 0xFFFF)
        wait(lambda: self.done, 10000, "services")

        self._write(self._handle(UUID_ANTIDOS), b"usetheforce...band")
        self._subscribe(UUID_DFU_CTRL)
        self._subscribe(UUID_API)
        self.api = self._handle(UUID_API)

        self.send(0x13, 0x0D, target=PRIMARY)      # réveil
        time.sleep_ms(1000)
        self.drive(0)                              # à l'arrêt
        self.stabilization(True)
        r, g, b = self.color
        self.send(0x1A, 0x3E, bytes([0, 0, 7, 7, r, g, b]))          # matrice
        self.send(0x1A, 0x1C, bytes([0x3F, 0, 0, 0, 255, 0, 0]))     # avant éteint, arrière rouge

    def disconnect(self):
        try:
            if self.conn is not None:
                self.ble.gap_disconnect(self.conn)
        except OSError:
            pass

    def _handle(self, uuid):
        for val_h, u in self.chars:
            if u == uuid:
                return val_h
        raise OSError("caractéristique introuvable")

    def _subscribe(self, uuid):
        val_h = self._handle(uuid)
        after = [h for h, _ in self.chars if h > val_h]
        limit = min(after) if after else val_h + 5
        self.cccds = []
        self.done = False
        self.ble.gattc_discover_descriptors(self.conn, val_h, limit - 1)
        wait(lambda: self.done, 5000, "descripteurs")
        good = [h for h in self.cccds if val_h < h < limit]
        self._write(min(good) if good else val_h + 1, b"\x01\x00")

    def _write(self, handle, data):
        if self.conn is None:
            raise OSError("déconnecté")
        self.write_ok = False
        self.ble.gattc_write(self.conn, handle, data, 1)
        wait(lambda: self.write_ok or self.conn is None, 2000, "écriture")
        if self.conn is None:
            raise OSError("déconnecté")
        if self.write_status:
            raise OSError("écriture refusée, statut %d" % self.write_status)

    # -------- commandes (Sphero API v2)
    def send(self, did, cid, payload=b"", target=SECONDARY):
        body = bytes([0x38, target, 0x01, did, cid, self.seq]) + bytes(payload)
        self.seq = (self.seq + 1) & 0xFF
        body += bytes([(~sum(body)) & 0xFF])
        pkt = bytearray([0x8D])
        for b in body:
            if b in (0x8D, 0xD8, 0xAB):
                pkt.append(0xAB)
                pkt.append(b & 0x77)
            else:
                pkt.append(b)
        pkt.append(0xD8)
        self._write(self.api, pkt)

    def reset_heading(self):
        self.send(0x16, 0x06)

    def stabilization(self, on):
        self.send(0x16, 0x0C, bytes([1 if on else 0]))

    def start_compass(self):
        """Le robot tourne sur lui-même pour chercher le nord magnétique."""
        self.stop_sensors()
        self.poll(0)                 # vide les anciens messages
        self.north = None
        self.north_ok = True
        self.send(0x18, 0x25)

    def turn(self, heading):
        """Tourne sur place vers un angle."""
        self.send(0x16, 0x07, struct.pack(">BHB", 0, heading % 360, 0))

    def drive(self, speed, reverse=False):
        # Toujours heading 0 : le robot reste face à sa direction de départ.
        # Pour reculer, on inverse les moteurs au lieu de faire demi-tour.
        self.send(0x16, 0x07, struct.pack(">BHB", speed, 0, 1 if reverse else 0))

    # -------- capteurs
    def stop_sensors(self):
        self.send(0x18, 0x00, struct.pack(">HBI", 0, 0, 0))

    def start_gyro(self):
        self.stop_sensors()
        self.send(0x18, 0x0C, struct.pack(">I", GYRO_MASK))
        self.send(0x18, 0x00, struct.pack(">HBI", 100, 0, 0))    # toutes les 100 ms

    def start_position(self):
        self.stop_sensors()
        self.send(0x18, 0x0C, struct.pack(">I", 0))
        self.send(0x18, 0x00, struct.pack(">HBI", 50, 0, POSITION_MASK))   # toutes les 50 ms

    def poll(self, n):
        """Renvoie les mesures reçues qui ont n valeurs (3 = gyroscope, 2 = position)."""
        while self.chunks:
            self.buf += self.chunks.pop(0)
        values = []
        while True:
            end = self.buf.find(b"\xd8")
            if end < 0:
                return values
            raw = bytes(self.buf[:end + 1])
            self.buf = self.buf[end + 1:]
            res = self._decode(raw)
            if res and not res[0] & 0x01 and res[1:3] == (0x18, 0x26) and len(res[3]) >= 2:
                d = res[3]                       # la boussole a trouvé le nord
                self.north_ok = len(d) < 3 or d[0] != 0
                self.north = struct.unpack(">h", d[-2:])[0] % 360
            elif res and not res[0] & 0x01 and res[1:3] == (0x18, 0x02) and len(res[3]) == 4 * n:
                values.append(struct.unpack(">%df" % n, res[3]))

    def _decode(self, raw):
        start = raw.find(b"\x8d")
        if start < 0:
            return None
        pkt = bytearray()
        esc = False
        for b in raw[start + 1:-1]:
            if esc:
                pkt.append(b | 0x88)
                esc = False
            elif b == 0xAB:
                esc = True
            else:
                pkt.append(b)
        if len(pkt) < 7 or (sum(pkt) & 0xFF) != 0xFF:     # somme de contrôle
            return None
        i = 1
        if pkt[0] & 0x10:
            i += 1
        if pkt[0] & 0x20:
            i += 1
        return pkt[0], pkt[i], pkt[i + 1], bytes(pkt[i + 3:-1])


def wait_shake(robots):
    """Attend qu'un robot (ou les deux si SHAKE_BOTH) soit secoué."""
    for robot in robots:
        robot.start_gyro()
    n = len(robots)
    strong = [[] for _ in range(n)]      # instants des mesures fortes
    shaken = [False] * n
    top = [0] * n
    count = [0] * n
    last_diag = time.ticks_ms()
    print("Secoue", "les deux robots" if SHAKE_BOTH else "un robot", "pour lancer le départ.")

    while True:
        now = time.ticks_ms()
        for i, robot in enumerate(robots):
            if robot.conn is None:
                raise OSError(robot.name + " déconnecté")
            for x, y, z in robot.poll(3):
                p = max(abs(x), abs(y), abs(z))
                count[i] += 1
                top[i] = max(top[i], p)
                if p > GYRO_THRESHOLD:
                    strong[i].append(now)
            strong[i] = [t for t in strong[i] if time.ticks_diff(now, t) < SHAKE_WINDOW_MS]
            if len(strong[i]) >= SHAKE_COUNT and not shaken[i]:
                shaken[i] = True
                print(robot.name, ": le sphéro est secoué")

        if all(shaken) or (any(shaken) and not SHAKE_BOTH):
            break

        if time.ticks_diff(now, last_diag) > 3000:
            for i, robot in enumerate(robots):
                print("[diag]", robot.name, "| mesures:", count[i], "| pic:", int(top[i]))
                if count[i] == 0:        # aucune mesure depuis 3 s : on relance
                    robot.start_gyro()
                count[i] = 0
                top[i] = 0
            last_diag = now
        time.sleep_ms(20)

    for robot in robots:
        robot.stop_sensors()


def align(robots):
    """Oriente tous les robots dans la même direction grâce à leur boussole."""
    print("Recherche du nord : ne touche pas les robots...")
    for robot in robots:
        robot.start_compass()
    t0 = time.ticks_ms()
    while any(robot.north is None for robot in robots):
        for robot in robots:
            if robot.conn is None:
                raise OSError(robot.name + " déconnecté")
            robot.poll(0)
        if time.ticks_diff(time.ticks_ms(), t0) > 20000:
            break
        time.sleep_ms(20)

    ok = True
    for robot in robots:
        if robot.north is None or not robot.north_ok:
            print(robot.name, ": nord introuvable")
            ok = False
        else:
            print(robot.name, ": nord trouvé à", robot.north, "degrés")
    if not ok:
        for robot in robots:
            robot.drive(0)
        print("Départ annulé. Éloigne les robots l'un de l'autre et des objets en métal.")
        return False

    for i, robot in enumerate(robots):
        robot.turn(robot.north + CAP_DEPART + CORRECTION[i])
    time.sleep_ms(2000)              # le temps de tourner
    for robot in robots:
        robot.reset_heading()        # cette direction devient le heading 0
        robot.drive(0)
    time.sleep_ms(300)
    return True


def roll(robots):
    """Fait rouler les robots selon MODE, puis les arrête."""
    n = len(robots)
    origin = [None] * n          # position de départ
    dist = [0] * n               # distance parcourue, en cm
    active = list(range(n))

    if MODE == "distance":
        for robot in robots:
            robot.start_position()
        t0 = time.ticks_ms()
        while None in origin:    # il faut connaître la position avant de partir
            for i, robot in enumerate(robots):
                for pos in robot.poll(2):
                    origin[i] = pos
            if time.ticks_diff(time.ticks_ms(), t0) > 3000:
                raise OSError("pas de mesure de position, départ annulé")
            time.sleep_ms(20)

    print("C'est parti ! Ctrl+C pour arrêter.")
    t0 = time.ticks_ms()
    last_order = None
    while active:
        now = time.ticks_ms()
        elapsed = time.ticks_diff(now, t0)
        send_order = last_order is None or time.ticks_diff(now, last_order) >= 200
        if send_order:
            last_order = now
        for i in list(active):
            robot = robots[i]
            try:
                finished = False
                if MODE == "temps":
                    finished = elapsed >= DUREE_S * 1000
                elif MODE == "distance":
                    for x, y in robot.poll(2):
                        dx, dy = x - origin[i][0], y - origin[i][1]
                        dist[i] = (dx * dx + dy * dy) ** 0.5 * 100      # mètres -> cm
                    finished = dist[i] >= DISTANCE_CM - FREINAGE_CM
                    if not finished and elapsed >= SECURITE_S * 1000:
                        print(robot.name, ": arrêt de sécurité")
                        finished = True
                if finished:
                    robot.drive(0)
                    active.remove(i)
                elif send_order:         # répété pour que le robot continue d'avancer
                    robot.drive(SPEED, SENS[i] == "recule")
            except OSError as e:
                print(robot.name, ":", e)
                if robot.conn is None:
                    print(robot.name, "est perdu (trop loin ?)")
                    active.remove(i)
        time.sleep_ms(10)

    time.sleep_ms(1000)                  # laisse les robots s'immobiliser
    for i, robot in enumerate(robots):
        if robot.conn is None:
            continue
        if MODE == "distance":
            for x, y in robot.poll(2):
                dx, dy = x - origin[i][0], y - origin[i][1]
                dist[i] = (dx * dx + dy * dy) ** 0.5 * 100
            print(robot.name, ": %.1f cm parcourus" % dist[i])
            robot.stop_sensors()
    print("Terminé.")


# ------------------------------------------------------------ Programme
def main():
    if MODE not in ("infini", "temps", "distance"):
        print('MODE doit être "infini", "temps" ou "distance"')
        return
    if len(SENS) != len(NAMES) or any(x not in ("avance", "recule") for x in SENS):
        print('SENS doit contenir "avance" ou "recule" pour chaque robot')
        return
    radio = Radio()
    if not radio.scan(NAMES):
        return
    robots = []
    try:
        for name, color in zip(NAMES, COLORS):
            robot = Sphero(radio, name, color)
            robots.append(robot)
            robot.connect()

        while True:                      # après chaque trajet, on peut secouer à nouveau
            wait_shake(robots)
            print("Pose les robots au sol, à 50 cm l'un de l'autre, dans n'importe quel sens.")
            for s in range(COUNTDOWN_S, 0, -1):
                print("Début dans", s)
                time.sleep(1)
            if align(robots):
                roll(robots)

    except KeyboardInterrupt:
        print("Arrêt demandé.")
    except OSError as e:
        print("Erreur :", e)
    finally:
        for robot in robots:             # on arrête chaque robot, quoi qu'il arrive
            for _ in range(3):
                try:
                    robot.drive(0)
                    robot.stabilization(True)
                    print(robot.name, "arrêté")
                    break
                except Exception as e:
                    if robot.conn is None or robot.api is None:
                        print(robot.name, "non joignable")
                        break
        time.sleep_ms(300)
        for robot in robots:
            robot.disconnect()


main()