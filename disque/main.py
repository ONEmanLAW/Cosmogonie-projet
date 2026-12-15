# Étape 2 : validation. Le bon badge n'est validé que si le disque est fermé (bouton appuyé).
from machine import Pin
import time
from mfrc522 import MFRC522

BADGE_OK = "33A7830E"  # remplace par l'UID affiché par lire_uid.py

# Bouton entre G14 et GND (pull-up interne, pas de résistance)
bouton = Pin(14, Pin.IN, Pin.PULL_UP)
lecteur = MFRC522(sck=18, mosi=13, miso=19, rst=22, cs=5)
valide = False
etat = None

while True:
    ferme = bouton.value() == 0  # 0 = appuyé à cause du pull-up
    uid = lecteur.lire_uid()

    if not ferme:
        valide = False  # disque ouvert : on repart de zéro
    elif uid == BADGE_OK:
        valide = True  # reste validé tant que le disque est fermé, même si on retire le badge

    if valide:
        msg = "VALIDÉ"
    elif not ferme:
        msg = "Disque ouvert" + (" : badge ignoré" if uid else "")
    elif uid:
        msg = "Mauvais badge : " + uid
    else:
        msg = "Disque fermé, en attente du badge"

    if msg != etat:  # n'affiche que quand ça change
        etat = msg
        print(msg, "| valide =", valide)
    time.sleep_ms(100)
