from machine import Pin
import dht
import time

capteur = dht.DHT11(Pin(4))   # DHT22 : remplacer par dht.DHT22(Pin(4))

HAUSSE = 8    # hausse d'humidité (en %) pour dire que l'oeuf est réchauffé
RETOUR = 4    # en dessous de cette hausse, l'oeuf est considéré refroidi


def lire():
    """Renvoie (température, humidité), ou None si la lecture échoue."""
    try:
        capteur.measure()
        return capteur.temperature(), capteur.humidity()
    except OSError:
        print("Erreur de lecture, vérifie le câblage")
        return None


# Calibration : moyenne de l'humidité ambiante
print("Calibration, ne touche pas le capteur...")
time.sleep(2)
mesures = []
while len(mesures) < 5:
    resultat = lire()
    if resultat:
        mesures.append(resultat[1])
    time.sleep(2)

reference = sum(mesures) / len(mesures)
print("Humidité de référence :", reference, "%")
print("Tu peux réchauffer l'oeuf !")

rechauffe = False

while True:
    resultat = lire()
    if resultat:
        temperature, humidite = resultat
        hausse = humidite - reference
        print("Humidité :", humidite, "% | Température :", temperature, "°C")

        if not rechauffe and hausse >= HAUSSE:
            rechauffe = True
            print("L'oeuf est réchauffé !")
        elif rechauffe and hausse <= RETOUR:
            rechauffe = False
            print("L'oeuf a refroidi")

    time.sleep(2)