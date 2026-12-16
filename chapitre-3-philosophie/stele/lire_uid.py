# Étape 1 : lance ce script, pose le badge, et recopie l'UID affiché dans main.py (BADGE_OK).
import time
from mfrc522 import MFRC522

lecteur = MFRC522(sck=18, mosi=13, miso=19, rst=22, cs=5)
print("Approche le badge du lecteur...")
dernier = None

while True:
    uid = lecteur.lire_uid()
    if uid and uid != dernier:
        print("UID du badge :", uid)
    dernier = uid
    time.sleep_ms(200)
