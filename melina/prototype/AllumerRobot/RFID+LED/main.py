# Lecteur de badge RFID-RC522 sur ESP32 (MicroPython / Thonny)
from machine import Pin, SPI
from neopixel import NeoPixel
import time

# ---------------- REGLAGES ----------------
PIN_SDA = 5      # SDA (aussi appele SS) du RC522
PIN_SCK = 18
PIN_MOSI = 15
PIN_MISO = 19
PIN_RST = 22

PIN_BANDE = 32     # fil DIN de la bande LED
NB_LEDS = 8        # nombre de LED a allumer
LUMINOSITE = 40    # 0 a 255 (reste bas si alimente par l'USB)

# Secondes avant reverrouillage automatique (retour au rouge).
# 0 = reste vert jusqu'au redemarrage de l'ESP32
DUREE_DEVERROUILLAGE = 0

# Vide = tous les badges sont acceptes.
# Pour limiter a tes badges, colle ici les UID affiches dans la console :
# BADGES_AUTORISES = ["A1B2C3D4", "11223344"]
BADGES_AUTORISES = []


# ---------------- PILOTE RC522 ----------------
def crc_a(data):
    crc = 0x6363
    for b in data:
        b ^= crc & 0xFF
        b ^= (b << 4) & 0xFF
        crc = (crc >> 8) ^ (b << 8) ^ (b << 3) ^ (b >> 4)
    return [crc & 0xFF, (crc >> 8) & 0xFF]


class RC522:
    def __init__(self, spi, cs, rst):
        self.spi = spi
        self.cs = cs
        self.cs.value(1)
        rst.value(0)
        time.sleep_ms(50)
        rst.value(1)
        time.sleep_ms(50)
        self.ecrire(0x01, 0x0F)   # reset logiciel
        time.sleep_ms(50)
        self.ecrire(0x2A, 0x80)   # minuterie : abandon apres 25 ms
        self.ecrire(0x2B, 0xA9)
        self.ecrire(0x2C, 0x03)
        self.ecrire(0x2D, 0xE8)
        self.ecrire(0x15, 0x40)   # modulation 100 % ASK
        self.ecrire(0x11, 0x3D)
        self.ecrire(0x14, self.lire(0x14) | 0x03)   # antenne allumee

    def ecrire(self, reg, val):
        self.cs.value(0)
        self.spi.write(bytes([(reg << 1) & 0x7E, val]))
        self.cs.value(1)

    def lire(self, reg):
        self.cs.value(0)
        self.spi.write(bytes([((reg << 1) & 0x7E) | 0x80]))
        val = self.spi.read(1)[0]
        self.cs.value(1)
        return val

    def version(self):
        return self.lire(0x37)

    def echanger(self, data, bits=0):
        """Envoie des octets au badge, renvoie sa reponse (ou None)."""
        self.ecrire(0x01, 0x00)
        self.ecrire(0x04, 0x7F)
        self.ecrire(0x0A, 0x80)
        for b in data:
            self.ecrire(0x09, b)
        self.ecrire(0x0D, bits)
        self.ecrire(0x01, 0x0C)
        self.ecrire(0x0D, 0x80 | bits)
        debut = time.ticks_ms()
        recu = False
        while time.ticks_diff(time.ticks_ms(), debut) < 50:
            irq = self.lire(0x04)
            if irq & 0x30:
                recu = True
                break
            if irq & 0x01:        # pas de reponse
                break
        self.ecrire(0x0D, bits)
        if not recu or self.lire(0x06) & 0x1B:
            return None
        return [self.lire(0x09) for _ in range(self.lire(0x0A))]

    def lire_uid(self):
        """Renvoie l'UID du badge present (ex. 'A1B2C3D4'), sinon None."""
        if not self.echanger([0x52], 7):
            return None
        uid = []
        for niveau in (0x93, 0x95, 0x97):
            r = self.echanger([niveau, 0x20])
            if not r or len(r) != 5 or r[0] ^ r[1] ^ r[2] ^ r[3] != r[4]:
                return None
            if r[0] != 0x88:      # UID complet
                uid += r[:4]
                return "".join("%02X" % b for b in uid)
            uid += r[1:4]         # UID long (7 octets) : on lit la suite
            trame = [niveau, 0x70] + r
            if not self.echanger(trame + crc_a(trame)):
                return None
        return None


# ---------------- PROGRAMME ----------------
bande = NeoPixel(Pin(PIN_BANDE, Pin.OUT), NB_LEDS)
deverrouille = False
heure_deverrouillage = 0


def couleur(rouge, vert, bleu):
    bande.fill((rouge, vert, bleu))
    bande.write()


def verrouiller():
    global deverrouille
    deverrouille = False
    couleur(LUMINOSITE, 0, 0)
    print("Verrouillé")


def deverrouiller():
    global deverrouille, heure_deverrouillage
    deverrouille = True
    heure_deverrouillage = time.ticks_ms()
    couleur(0, LUMINOSITE, 0)
    print("Autorisation accordée, déverrouillage des fonctionnalités")


def badge_detecte(uid):
    print("Badge :", uid)
    if not BADGES_AUTORISES or uid in BADGES_AUTORISES:
        deverrouiller()
        # Ajoute ici ce qui doit se lancer une fois deverrouille
    else:
        print("Accès refusé")


def main():
    verrouiller()
    spi = SPI(2, baudrate=1000000, polarity=0, phase=0,
              sck=Pin(PIN_SCK), mosi=Pin(PIN_MOSI), miso=Pin(PIN_MISO))
    lecteur = RC522(spi, Pin(PIN_SDA, Pin.OUT, value=1), Pin(PIN_RST, Pin.OUT))

    v = lecteur.version()
    if v in (0x00, 0xFF):
        print("RC522 non détecté (0x%02X) : vérifie le câblage et le 3.3V" % v)
        return
    print("RC522 détecté (version 0x%02X). Passe un badge..." % v)

    dernier = None
    absences = 0
    while True:
        uid = lecteur.lire_uid()
        if uid:
            absences = 0
            if uid != dernier:    # un seul message par passage
                dernier = uid
                badge_detecte(uid)
        else:
            absences += 1
            if absences >= 5:     # badge retire
                dernier = None
        if deverrouille and DUREE_DEVERROUILLAGE > 0:
            ecoule = time.ticks_diff(time.ticks_ms(), heure_deverrouillage)
            if ecoule >= DUREE_DEVERROUILLAGE * 1000:
                verrouiller()
        time.sleep_ms(100)


main()