"""D'où vient le son : le micro branché sur l'ESP32 (câble USB), ou le micro du Mac pour tester sans ESP32.
Les deux donnent la même chose : des paquets de 512 échantillons (32 ms), nombres entre -1 et 1, à 16 000 Hz.

Test du branchement, sans l'IA (affiche le volume du micro) :
    .venv/bin/python autre/micro/esp32.py            (Windows : .venv\\Scripts\\python autre\\micro\\esp32.py)
"""
import os, queue, sys, time
import numpy as np
import serial
from serial.tools import list_ports

# Le micro branché sur l'ESP32 (schémas de branchement dans esp32_micro.py) :
#   "analogique" = la petite carte rouge avec AO / DO (aujourd'hui), ou un MAX9814
#   "i2s"        = un INMP441 (meilleur son)
TYPE_MICRO = "analogique"
BROCHE_AO = 34                              # micro analogique : la broche où arrive AO
BROCHES = {"sck": 14, "ws": 15, "sd": 32}   # micro I2S
# Si la barre de volume bouge à peine quand tu parles (moins de 0,01) : monte ce nombre (2, 4, 8...)
GAIN_ESP32 = 1

FREQUENCE = 16000
ECHANTILLONS = 512                 # par paquet
ENTETE = b"\xa5\x5a"
TAILLE_PAQUET = len(ENTETE) + ECHANTILLONS * 2
VITESSE_LENTE = 115200             # celle de MicroPython, pour lui envoyer le code
VITESSE_RAPIDE = 921600            # celle du son
CODE_ESP32 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esp32_micro.py")
PUCES_USB_ESP32 = {0x10C4, 0x1A86, 0x0403, 0x303A}  # CP210x, CH340, FTDI, Espressif


def trouver_port():
    """Le port USB de l'ESP32 (ex. /dev/cu.usbserial-0001 sur Mac, COM3 sur Windows), ou None."""
    for port in list_ports.comports():
        if port.vid in PUCES_USB_ESP32:
            return port.device
    return None


class Decodeur:
    """Retrouve les paquets de son dans le flux d'octets, même s'il commence au milieu d'un paquet.
    Un paquet n'est gardé que s'il est suivi d'un autre en-tête : le son peut contenir A5 5A par hasard."""

    def __init__(self):
        self.reste = b""

    def ajouter(self, octets):
        """Renvoie la liste des paquets complets reçus (tableaux numpy entre -1 et 1)."""
        donnees = self.reste + octets
        paquets, debut = [], 0
        while True:
            debut = donnees.find(ENTETE, debut)
            if debut < 0 or debut + TAILLE_PAQUET + len(ENTETE) > len(donnees):
                break
            fin = debut + TAILLE_PAQUET
            if donnees[fin:fin + len(ENTETE)] != ENTETE:
                debut += 1  # faux en-tête (du son qui ressemblait à A5 5A) : on cherche plus loin
                continue
            son = np.frombuffer(donnees[debut + len(ENTETE):fin], dtype="<i2")
            paquets.append(son.astype(np.float32) / 32768)
            debut = fin
        # On garde le paquet pas encore complet. Sans en-tête trouvé : juste le dernier octet (un en-tête coupé en deux)
        self.reste = donnees[debut:] if debut >= 0 else donnees[-1:]
        return paquets


def probleme_de_branchement(paquet):
    """Regarde un paquet tel qu'il arrive de l'ESP32. Renvoie ce qui cloche, ou None si ça a l'air bon."""
    if TYPE_MICRO == "i2s":
        if not paquet.any():
            return f"que des zéros : vérifie le branchement {BROCHES} (L/R à GND, VDD à 3V3)"
        return None
    # Analogique : -0,5 = 0 V sur AO, +0,5 = 3,3 V, le milieu = 1,65 V
    if abs(float(paquet.mean())) > 0.45:
        return (f"AO reste collé à 0 V ou 3,3 V : AO bien branché sur GPIO {BROCHE_AO} ? "
                "Sinon tourne la vis du potentiomètre (le bleu) jusqu'à ce que la barre de volume réagisse.")
    if np.ptp(paquet) == 0:
        return f"le signal ne bouge pas du tout : AO bien branché sur GPIO {BROCHE_AO} ?"
    return None


def sans_decalage(paquet):
    """Un micro analogique ne tourne pas autour de 0 mais autour d'une tension fixe : on l'enlève.
    Puis on monte le volume si besoin (GAIN_ESP32)."""
    return (paquet - np.float32(paquet.mean())) * GAIN_ESP32


class MicroESP32:
    def __init__(self, port):
        self.port = port
        self.ferme = False

    def __enter__(self):
        self.liaison = serial.Serial()
        self.liaison.port, self.liaison.baudrate, self.liaison.timeout = self.port, VITESSE_LENTE, 0.2
        self.liaison.dtr = self.liaison.rts = False
        self.liaison.open()
        self.redemarrer()                  # repart de zéro, au cas où le son tournait encore (programme mal fermé)
        time.sleep(1.5)                    # le temps que MicroPython démarre
        self.liaison.write(b"\r\x03\x03")  # Ctrl+C : arrête le main.py de l'ESP32 s'il tourne
        time.sleep(0.3)
        self.liaison.write(b"\x01")        # Ctrl+A : mode « raw REPL », pour envoyer du code d'un coup
        time.sleep(0.3)
        self.liaison.reset_input_buffer()
        with open(CODE_ESP32, encoding="utf-8") as f:
            code = f.read()
        if TYPE_MICRO == "analogique":
            code += f"\ndemarrer_analogique({BROCHE_AO}, {VITESSE_RAPIDE})\n"
        else:
            code += "\ndemarrer_i2s({sck}, {ws}, {sd}, {vitesse})\n".format(vitesse=VITESSE_RAPIDE, **BROCHES)
        self.liaison.write(code.encode() + b"\x04")  # Ctrl+D : exécute

        recu, limite = b"", time.time() + 5
        while b"PRET" not in recu:
            recu += self.liaison.read(1000)
            if b"Error" in recu or time.time() > limite:
                self.__exit__()
                texte = recu.replace(b"\x04", b"").decode(errors="replace").strip()
                raise RuntimeError("l'ESP32 n'a pas démarré le micro : " + (texte or "pas de réponse (bien MicroPython ?)"))
        self.liaison.baudrate = VITESSE_RAPIDE
        self.liaison.reset_input_buffer()
        return self

    def lire(self):
        """Donne les paquets de son, un par un, sans fin."""
        decodeur, muet_depuis = Decodeur(), time.time()
        while True:
            try:
                octets = self.liaison.read(4096)
            except (serial.SerialException, OSError):
                if self.ferme:
                    return  # on est en train de quitter : le port vient d'être fermé, ce n'est pas une erreur
                raise
            for paquet in decodeur.ajouter(octets):
                self.tension_ao = round((float(paquet.mean()) + 0.5) * 3.3, 2)  # pour le test du branchement
                probleme = probleme_de_branchement(paquet)
                if not probleme:
                    muet_depuis = time.time()
                elif time.time() - muet_depuis > 3:  # pendant 3 s : on prévient (sans arrêter)
                    print("Micro :", probleme, flush=True)
                    muet_depuis = time.time()
                yield sans_decalage(paquet)

    def redemarrer(self):
        """Appuie sur le bouton EN de l'ESP32, par le câble (fil RTS)."""
        self.liaison.rts = True
        time.sleep(0.1)
        self.liaison.rts = False

    def __exit__(self, *erreur):
        self.ferme = True
        self.redemarrer()  # l'ESP32 arrête d'envoyer le son et revient à son état normal
        self.liaison.close()


class MicroDuMac:
    """Le micro de l'ordinateur, pour tester sans l'ESP32."""

    def __enter__(self):
        import sounddevice  # importé ici : pas besoin de la bibliothèque si on n'utilise que l'ESP32
        self.file = queue.Queue()
        self.flux = sounddevice.InputStream(samplerate=FREQUENCE, channels=1, dtype="float32", blocksize=ECHANTILLONS,
                                            callback=lambda son, *_: self.file.put(son[:, 0].copy()))
        self.flux.start()
        return self

    def lire(self):
        while True:
            yield self.file.get()

    def __exit__(self, *erreur):
        self.flux.stop()
        self.flux.close()


def ouvrir_micro(micro_du_mac=False):
    """L'ESP32 s'il est branché, sinon le micro de l'ordinateur."""
    port = None if micro_du_mac else trouver_port()
    if port:
        print("Micro : ESP32 trouvé sur", port, "- micro", TYPE_MICRO, flush=True)
        return MicroESP32(port)
    if not micro_du_mac:
        print("Micro : pas d'ESP32 branché en USB -> micro de l'ordinateur", flush=True)
    return MicroDuMac()


if __name__ == "__main__":  # test du branchement : une barre qui bouge quand on parle (Ctrl+C pour quitter)
    import signal
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))  # arrêt propre aussi si on le coupe autrement que par Ctrl+C
    with ouvrir_micro("--micro-du-mac" in sys.argv) as micro:
        for numero, paquet in enumerate(micro.lire()):
            if numero % 8 == 0:  # ~4 fois par seconde
                volume = float(np.sqrt(np.mean(paquet ** 2)))
                tension = f"  (AO à {micro.tension_ao:.2f} V, idéal vers 1,65 V)" if TYPE_MICRO == "analogique" and hasattr(micro, "tension_ao") else ""
                print(f"volume {volume:.4f}{tension} " + "#" * min(60, int(volume * 600)), flush=True)
