# ESP32 n°2 : la stèle. Valide le badge seulement si le disque est fermé.
# Avec boot.py (connecte le Wi-Fi) et ws.py de ce dossier, sur la même carte.
# Le serveur nous transmet l'état du disque dès qu'il change.
import time
from ws import Connexion
from mfrc522 import MFRC522

BADGE_OK = "33A7830E"  # l'UID affiché par lire_uid.py

lecteur = MFRC522(sck=18, mosi=13, miso=19, rst=22, cs=5)
connexion = None
disque_ferme = False
valide = False
etat = None
dernier_envoi = 0

while True:
    if connexion is None:
        disque_ferme = False  # pas de serveur = on ne sait pas : on considère le disque ouvert
        try:
            connexion = Connexion("Stèle")
            print("Connecté au serveur")
            etat = None  # renvoie l'état tout de suite
        except OSError as e:
            print("Serveur injoignable :", e, "- nouvel essai dans 3 s")
            time.sleep(3)
            continue

    try:
        while True:
            message = connexion.recevoir()
            if message is None:
                break
            if message.get("nom") == "Disque":
                disque_ferme = message.get("ferme") is True and message.get("connecte") is True
    except (OSError, ValueError) as e:
        print("Connexion perdue :", e)
        connexion.fermer()
        connexion = None
        continue

    uid = lecteur.lire_uid()
    if not disque_ferme:
        valide = False  # disque ouvert : on repart de zéro
    elif uid == BADGE_OK:
        valide = True  # reste validé tant que le disque est fermé, même si on retire le badge

    if valide:
        msg = "VALIDÉ"
    elif not disque_ferme:
        msg = "disque ouvert" + (" : badge " + uid + " détecté, pas validé" if uid else "")
    elif uid:
        msg = "mauvais badge : " + uid
    else:
        msg = "disque fermé, en attente du badge"

    # on envoie dès que ça change, et toutes les secondes pour dire « je suis toujours là »
    if msg != etat or time.ticks_diff(time.ticks_ms(), dernier_envoi) > 1000:
        if msg != etat:
            print(msg, "| valide =", valide)
        etat = msg
        try:
            connexion.envoyer({"connecte": True, "valide": valide, "mouvement": msg})
        except OSError as e:
            print("Connexion perdue :", e)
            connexion.fermer()
            connexion = None
        dernier_envoi = time.ticks_ms()
    time.sleep_ms(100)
