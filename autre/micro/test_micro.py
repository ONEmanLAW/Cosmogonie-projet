"""Tests, sans micro, sans ESP32 et sans l'IA."""
import numpy as np
from esp32 import Decodeur, ENTETE, ECHANTILLONS, FREQUENCE
from main import est_une_hallucination, DecoupeurDePhrases
from ordres import comprendre, Ordre, VITESSE_NORMALE, VITESSE_RAPIDE


def ordre(phrase, dernier=None):  # ce qui s'affiche, ex. "GAUCHE 45°", "AVANCE vite 3 s"
    o = comprendre(phrase, dernier)
    return str(o) if o else None


# STOP : toujours en premier (sécurité)
assert ordre("Arrête-toi") == "STOP"
assert ordre("Avance... non, stop !") == "STOP"
assert ordre("Attends !") == "STOP" and ordre("Ça suffit.") == "STOP"
assert ordre("Encore un peu... stop !", Ordre("TOURNE", angle=-45)) == "STOP"

# Avance / recule : durée normale, « un peu », secondes, distances, vitesse
assert ordre("Avance !") == "AVANCE 3 s"
assert ordre("Avance tout droit") == "AVANCE 3 s"            # « droit » n'est pas « droite »
assert ordre("Recule un peu.") == "RECULE 1 s"
assert ordre("Avance pendant 5 secondes") == "AVANCE 5 s"
assert ordre("Avance deux secondes") == "AVANCE 2 s"
assert ordre("Avance 30 secondes") == "AVANCE 10 s"          # jamais plus de DUREE_LIMITE
assert ordre("Avance doucement") == "AVANCE doucement 3 s"
assert ordre("Recule vite !") == "RECULE vite 3 s"
assert ordre("Rover, évite le mur") is None                  # « vite » dans « évite » ne compte pas
assert comprendre("Avance de 60 centimètres").duree == 1.0   # 60 cm à 60 cm/s (vitesse 120, à mesurer)
assert comprendre("Avance d'un mètre").duree == round(100 / 60, 1)
assert comprendre("Avance vite").moteurs() == (1, VITESSE_RAPIDE, 1, VITESSE_RAPIDE)
assert comprendre("Recule").moteurs() == (2, VITESSE_NORMALE, 2, VITESSE_NORMALE)

# Sans verbe, juste après un mouvement : vitesse, « encore », « continue »
avance = Ordre("AVANCE")
assert ordre("Plus vite !", avance) == "AVANCE vite 3 s"
assert ordre("Ralentis.", avance) == "AVANCE doucement 3 s"
assert ordre("Continue", avance) == "AVANCE 3 s"
assert ordre("Encore un peu", Ordre("RECULE")) == "RECULE 1 s"
assert ordre("Plus vite !") is None                          # rien avant : rien

# Virages : « tourne » = 45°, « quart de tour » = 90°, « demi-tour » = 180°, « encore un peu » = 15°
assert ordre("Rover, tourne à gauche s'il te plaît") == "GAUCHE 45°"
assert ordre("Tourne à droite.") == "DROITE 45°"
assert ordre("Tourne !") == "DROITE 45°"                     # sans préciser : à droite
assert ordre("Fais un quart de tour à gauche") == "GAUCHE 90°"
assert ordre("Fais demi-tour") == "DROITE 180°"
assert ordre("Demi-tour par la gauche") == "GAUCHE 180°"
assert ordre("Tourne un peu à gauche") == "GAUCHE 15°"
assert ordre("Encore un peu", Ordre("TOURNE", angle=-45)) == "GAUCHE 15°"
assert ordre("Un peu plus.", Ordre("TOURNE", angle=45)) == "DROITE 15°"
assert ordre("Encore", Ordre("TOURNE", angle=-45)) == "GAUCHE 15°"
assert ordre("Encore un peu") is None                        # pas de virage récent : rien
assert ordre("Avance encore un peu", Ordre("TOURNE", angle=-45)) == "AVANCE 1 s"
assert comprendre("Tourne à gauche").angle == -45            # négatif = à gauche (cap du RVR)

# Plusieurs ordres à la suite, dans une seule phrase
from ordres import comprendre_suite
suite = lambda phrase, dernier=None: [str(o) for o in comprendre_suite(phrase, dernier)]
assert suite("Tourne à gauche, puis avance 2 secondes, puis fais demi-tour.") == ["GAUCHE 45°", "AVANCE 2 s", "DROITE 180°"]
assert suite("Avance et tourne à droite et recule un peu") == ["AVANCE 3 s", "DROITE 45°", "RECULE 1 s"]
assert suite("Tourne à gauche, encore un peu, puis avance doucement") == ["GAUCHE 45°", "GAUCHE 15°", "AVANCE doucement 3 s"]
assert suite("Avance, plus vite, ensuite stop") == ["STOP"]               # un stop annule tout
assert suite("Avance de 1,5 mètre") == [str(comprendre("Avance de 1,5 mètre"))]  # la virgule d'un nombre ne coupe pas
assert comprendre("Avance de 1,5 mètre").duree == round(150 / 60, 1)
assert suite("Tourne à gauche, tourne à gauche.") == ["GAUCHE 45°"]       # Whisper qui se répète : une seule fois
assert suite("Bonjour rover, ça va ?") == []
assert suite("Encore un peu", Ordre("TOURNE", angle=-45)) == ["GAUCHE 15°"]  # suit l'ordre d'avant la phrase

assert ordre("Bonjour le rover") is None
assert est_une_hallucination("Sous-titres réalisés par la communauté d'Amara.org")
assert est_une_hallucination(" . ")
assert not est_une_hallucination("Avance")
print("ok ordres")


# Décodeur : retrouve les paquets même coupés n'importe où, même avec un faux en-tête dans le son
def paquet(valeur):
    son = np.full(ECHANTILLONS, valeur, dtype="<i2")
    son[10:12] = [0x5AA5, 0x5AA5]  # contient les octets A5 5A A5 5A : un faux en-tête
    return ENTETE + son.tobytes()


flux = b"\x12\x34" + paquet(1000) + paquet(-2000) + paquet(3000) + paquet(4000)
decodeur, recus = Decodeur(), []
for i in range(0, len(flux), 333):  # arrive par morceaux de taille quelconque, comme sur le câble
    recus += decodeur.ajouter(flux[i:i + 333])
assert [round(p[0] * 32768) for p in recus] == [1000, -2000, 3000], [p[0] * 32768 for p in recus]  # le 4e attend la suite
assert all(len(p) == ECHANTILLONS for p in recus)
print("ok décodeur")


# Découpage des phrases : silence, 1 s de « voix », silence -> une seule phrase d'environ 1 s
def morceaux(secondes, volume):
    temps = np.arange(int(secondes * FREQUENCE)) / FREQUENCE
    son = (volume * np.sin(2 * np.pi * 200 * temps)).astype(np.float32)
    return [son[i:i + ECHANTILLONS] for i in range(0, len(son) - ECHANTILLONS + 1, ECHANTILLONS)]


decoupeur = DecoupeurDePhrases()
phrases = [p for m in morceaux(2, 0.002) + morceaux(1, 0.3) + morceaux(2, 0.002) if (p := decoupeur.ajouter(m)) is not None]
assert len(phrases) == 1, len(phrases)
assert 1.0 < len(phrases[0]) / FREQUENCE < 2.5, len(phrases[0]) / FREQUENCE

decoupeur = DecoupeurDePhrases()  # un claquement de 0,1 s n'est pas une phrase
assert not [p for m in morceaux(1, 0.002) + morceaux(0.1, 0.5) + morceaux(2, 0.002) if decoupeur.ajouter(m) is not None]
print("ok phrases")


# Micro analogique : AO pas branché (collé à 0 V) ou signal plat = alerte ; un vrai son autour de 1,65 V = ok
import esp32
esp32.TYPE_MICRO = "analogique"
assert esp32.probleme_de_branchement(np.full(ECHANTILLONS, -0.5, np.float32))       # AO à 0 V
assert esp32.probleme_de_branchement(np.full(ECHANTILLONS, 0.1, np.float32))        # ne bouge pas
voix = 0.1 + 0.02 * np.sin(np.arange(ECHANTILLONS, dtype=np.float32))
assert esp32.probleme_de_branchement(voix) is None
assert abs(float(esp32.sans_decalage(voix).mean())) < 1e-6  # recentré autour de 0
esp32.TYPE_MICRO = "i2s"
assert esp32.probleme_de_branchement(np.zeros(ECHANTILLONS, np.float32))
print("ok branchement")


# Pilote : enchaîne les ordres, pause quand on parle, reprend, et un STOP vide tout (faux rover, sans Bluetooth)
import time
import pilote
from ordres import Ordre


class FauxRover:
    def __init__(self):
        self.move, self.fin_virage, self.journal = "STOP", 0.0, []

    def tourner(self, angle):  # comme le vrai : repasse à STOP une fois le virage fini (ici 0,2 s)
        self.journal.append(f"tourner {angle}")
        self.fin_virage = time.time() + 0.2
        self.move = "ROTATION"
        threading.Timer(0.2, lambda: setattr(self, "move", "STOP") if self.move == "ROTATION" else None).start()

    def reprendre_virage(self, secondes):
        self.journal.append("reprendre virage")
        self.move = "ROTATION"
        threading.Timer(secondes, lambda: setattr(self, "move", "STOP") if self.move == "ROTATION" else None).start()


import threading
rover = FauxRover()
recit = []
p = pilote.Pilote(rover, raconter=recit.append)
p.executer([Ordre("TOURNE", angle=-45), Ordre("AVANCE", duree=0.3), Ordre("RECULE", duree=0.2)])
time.sleep(0.1)
assert rover.journal == ["tourner -45"], rover.journal
time.sleep(0.25)
assert rover.move == (1, 120, 1, 120), rover.move                  # virage fini -> avance
p.pause()
assert rover.move == "STOP"                                          # quelqu'un parle : arrêt immédiat
time.sleep(0.5)
assert rover.move == "STOP"                                          # reste arrêté pendant la pause
p.reprendre()
assert rover.move == (1, 120, 1, 120)                                # reprend l'avance (il restait ~0,15 s)
time.sleep(0.25)
assert rover.move == (2, 120, 2, 120), rover.move                   # puis recule (0,2 s)
time.sleep(0.3)
assert rover.move == "STOP" and recit[-1] == "■ fini", recit        # tout est fait : arrêt
p.executer([Ordre("AVANCE", duree=5), Ordre("TOURNE", angle=90)])
time.sleep(0.1)
p.executer([Ordre("STOP")])
assert rover.move == "STOP" and p.a_faire == [] and recit[-1] == "■ stop"
print("ok pilote")
