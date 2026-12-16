# ESP32 n°1 : le disque. Dit au serveur si le disque est fermé (bouton appuyé).
# Avec boot.py (connecte le Wi-Fi) et ws.py de ce dossier, sur la même carte.
from machine import Pin
import time
from ws import Connexion

# Bouton entre G14 et GND (pull-up interne, pas de résistance)
bouton = Pin(14, Pin.IN, Pin.PULL_UP)
connexion = None
ferme = None
dernier_envoi = 0

while True:
    if connexion is None:
        try:
            connexion = Connexion("Disque")
            print("Connecté au serveur")
            ferme = None  # renvoie l'état tout de suite
        except OSError as e:
            print("Serveur injoignable :", e, "- nouvel essai dans 3 s")
            time.sleep(3)
            continue

    appuye = bouton.value() == 0  # 0 = appuyé à cause du pull-up
    try:
        while connexion.recevoir():  # vide les messages des autres appareils (le disque n'en a pas besoin)
            pass
        # on envoie dès que ça change, et toutes les secondes pour dire « je suis toujours là »
        if appuye != ferme or time.ticks_diff(time.ticks_ms(), dernier_envoi) > 1000:
            if appuye != ferme:
                print("Disque fermé" if appuye else "Disque ouvert", appuye)
            ferme = appuye
            connexion.envoyer({"connecte": True, "ferme": ferme, "mouvement": "fermé" if ferme else "ouvert"})
            dernier_envoi = time.ticks_ms()
    except (OSError, ValueError) as e:
        print("Connexion perdue :", e)
        connexion.fermer()
        connexion = None
    time.sleep_ms(50)
