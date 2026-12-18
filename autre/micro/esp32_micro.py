"""Tourne SUR l'ESP32 (MicroPython) : lit le micro et envoie le son au PC par le câble USB.

On ne le copie pas sur la carte : autre/micro/esp32.py l'envoie à chaque lancement, puis appelle
demarrer_analogique() ou demarrer_i2s() selon le micro choisi (TYPE_MICRO dans autre/micro/esp32.py).
Rien n'est enregistré sur l'ESP32, son main.py n'est pas touché.

Micro ANALOGIQUE (carte rouge avec AO et DO, type KY-037 / KY-038 ; MAX9814 pareil) :
    Micro  ->  ESP32
    +      ->  3V3
    G      ->  GND
    AO     ->  GPIO 34     (le son ; une broche « ADC1 » : 32 à 39, les autres ne marchent plus avec le Wi-Fi)
    DO     ->  rien        (DO dit seulement « bruit fort ou pas », inutile pour la voix)

Micro I2S (INMP441, meilleur son, à acheter) :
    VDD -> 3V3, GND -> GND, L/R -> GND, SCK -> GPIO 14, WS -> GPIO 15, SD -> GPIO 32

Le son part en paquets : 2 octets d'en-tête (A5 5A) + 512 échantillons de 16 bits (32 ms de son).
Le câble USB de MicroPython est bloqué à 115 200 bauds, trop lent pour du son (il faut 32 000 octets/s) :
on branche un 2e port série, réglé à 921 600 bauds, sur les mêmes broches que l'USB (TX=1, RX=3).
"""
from machine import Pin, ADC, I2S, UART
import machine, micropython, time

ENTETE = b"\xa5\x5a"
FREQUENCE = 16000    # échantillons par seconde (ce qu'attend Whisper)
ECHANTILLONS = 512   # par paquet


def passer_en_rapide(vitesse):
    print("PRET")         # le PC attend ce mot pour passer à la vitesse rapide
    time.sleep_ms(200)    # laisse le temps au PC de changer de vitesse
    return UART(1, vitesse, tx=1, rx=3, txbuf=4096)


@micropython.native
def mesurer(lire, son, periode, t):
    """Remplit le paquet : une mesure toutes les `periode` microsecondes. Renvoie l'heure de la prochaine mesure.
    La mesure va de 0 à 4095 ; on l'agrandit (x 8) et on la centre autour de 0 pour en faire du son 16 bits.
    (Le PC enlève ensuite le petit décalage qui reste.)"""
    for i in range(0, len(son), 2):
        v = (lire() << 3) - 16384
        son[i] = v & 0xFF
        son[i + 1] = (v >> 8) & 0xFF
        t = time.ticks_add(t, periode)
        while time.ticks_diff(t, time.ticks_us()) > 0:  # attend l'heure exacte de la prochaine mesure
            pass
    return t


def demarrer_analogique(broche, vitesse):
    machine.freq(240000000)  # l'ESP32 à fond, pour tenir 16 000 mesures par seconde
    micro = ADC(Pin(broche))
    micro.atten(ADC.ATTN_11DB)  # mesure de 0 à 3,3 V
    micro.width(ADC.WIDTH_12BIT)
    usb = passer_en_rapide(vitesse)
    son = bytearray(ECHANTILLONS * 2)
    t = time.ticks_us()
    while True:           # s'arrête quand le PC redémarre la carte (en fermant le programme)
        t = mesurer(micro.read, son, 1000000 // FREQUENCE, t)
        usb.write(ENTETE)
        usb.write(son)


def demarrer_i2s(sck, ws, sd, vitesse):
    micro = I2S(0, sck=Pin(sck), ws=Pin(ws), sd=Pin(sd), mode=I2S.RX,
                bits=16, format=I2S.MONO, rate=FREQUENCE, ibuf=16000)
    usb = passer_en_rapide(vitesse)
    son = bytearray(ECHANTILLONS * 2)
    while True:
        micro.readinto(son)
        usb.write(ENTETE)
        usb.write(son)
