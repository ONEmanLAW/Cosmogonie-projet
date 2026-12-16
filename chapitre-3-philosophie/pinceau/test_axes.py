# Test : quel axe du gyroscope bouge quand je tourne le pinceau ? À lancer dans Thonny (pas besoin du serveur).
# Tourne le pinceau dans UN mouvement à la fois et lis la console, puis reporte le résultat en haut de main.py.
from machine import Pin, I2C
import struct, time

i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
trouves = [a for a in i2c.scan() if a in (0x68, 0x69)]
if not trouves:
    raise OSError("MPU-6050 introuvable : vérifie SCL -> G22, SDA -> G21, VCC -> 3V3, GND -> GND")
ADRESSE = trouves[0]
i2c.writeto_mem(ADRESSE, 0x6B, b"\x00")  # réveille le capteur
time.sleep_ms(50)
i2c.writeto_mem(ADRESSE, 0x1B, b"\x00")  # ±250 °/s, soit 131 unités par °/s

print("1. Tourne le poignet vers la DROITE  -> AXE_GAUCHE_DROITE = l'axe affiché, SENS_X = 1 si « + », -1 si « - »")
print("2. LÈVE la pointe du pinceau         -> AXE_HAUT_BAS = l'axe affiché, SENS_Y = -1 si « + », 1 si « - »")
while True:
    vitesses = [g / 131 for g in struct.unpack(">hhh", i2c.readfrom_mem(ADRESSE, 0x43, 6))]
    axe = max(range(3), key=lambda i: abs(vitesses[i]))  # l'axe qui tourne le plus
    if abs(vitesses[axe]) > 30:  # en °/s : on ignore les petits tremblements
        print("axe", axe, "(" + "XYZ"[axe] + ")", " sens", "+" if vitesses[axe] > 0 else "-", "  %d °/s" % vitesses[axe])
    time.sleep_ms(150)
