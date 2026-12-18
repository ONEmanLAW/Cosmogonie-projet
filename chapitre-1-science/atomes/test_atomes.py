import numpy as np
import cv2
import molecule
from molecule import Validation, etapes_validees, trouver_cubes, SECONDES_POUR_VALIDER, SECONDES_SANS_CUBE_RESET


def depuis_hsv(h, s, v):
    return tuple(int(x) for x in cv2.cvtColor(np.uint8([[[h, s, v]]]), cv2.COLOR_HSV2BGR)[0, 0])


# Nos papiers et ce qui leur ressemble, mesurés devant la caméra (valeurs médianes)
JAUNE = depuis_hsv(21, 145, 235)       # le carré jaune orangé
CARTON = depuis_hsv(15, 90, 125)        # le carton kraft sur lequel il est posé
PEAU = depuis_hsv(8, 140, 187)          # visage bien éclairé
PLAFOND = depuis_hsv(15, 130, 214)      # un plafond blanc éclairé en lumière chaude
BLEU = depuis_hsv(103, 250, 207)        # le carré bleu
BLEU_OMBRE = depuis_hsv(98, 110, 100)   # une face du même origami, à l'ombre
ECRAN = depuis_hsv(101, 38, 237)        # un écran blanc bleuté
# Couleurs de papier typiques, pour les autres couleurs connues (BGR)
NOIR, ROUGE, FUCHSIA = (20, 20, 20), (30, 30, 200), (180, 105, 255)
VERT, ORANGE = (60, 170, 50), (30, 130, 240)
MOLECULE_DU_PROJET = list(molecule.ATTENDU)


def feuille(*cubes):
    image = np.full((480, 640, 3), 235, np.uint8)
    for couleur, x in cubes:
        cv2.rectangle(image, (x, 200), (x + 80, 280), couleur, -1)
    return image


def couleurs(image):
    return [c["couleur"] for c in trouver_cubes(image)]


# Nos origamis : jaune / bleu / jaune, quelle que soit leur forme (pas besoin d'un carré parfait)
molecule.ATTENDU[:] = [("jaune", "O"), ("bleu", "C"), ("jaune", "O")]
image = np.full((720, 1280, 3), 200, np.uint8)
for x, couleur in ((250, JAUNE), (520, BLEU), (790, JAUNE)):
    hexagone = np.array([(x + 110 + 110 * np.cos(t), 360 + 110 * np.sin(t)) for t in np.arange(6) * np.pi / 3], np.int32)
    cv2.fillPoly(image, [hexagone], couleur)
cv2.rectangle(image, (622, 260), (634, 460), BLEU_OMBRE, -1)  # un pli à l'ombre
assert couleurs(image) == ["jaune", "bleu", "jaune"], couleurs(image)
# Une peau bien éclairée (même grande et bien ronde) et un plafond éclairé ne sont pas du jaune,
# un écran bleuté n'est pas du bleu
image = np.full((720, 1280, 3), 200, np.uint8)
cv2.ellipse(image, (300, 360), (120, 160), 0, 0, 360, PEAU, -1)
cv2.rectangle(image, (600, 200), (900, 450), ECRAN, -1)
cv2.rectangle(image, (950, 200), (1200, 450), PLAFOND, -1)
assert couleurs(image) == [], couleurs(image)
# Une main qui tient l'origami : on trouve toujours l'origami
image = np.full((720, 1280, 3), 200, np.uint8)
cv2.ellipse(image, (480, 450), (150, 110), 0, 0, 360, PEAU, -1)
cv2.rectangle(image, (420, 260), (620, 460), JAUNE, -1)
assert couleurs(image) == ["jaune"], couleurs(image)
# Un petit reflet jaune à côté de vrais origamis : ignoré (bien plus petit qu'eux)
image = feuille((JAUNE, 100), (BLEU, 200))
cv2.circle(image, (520, 100), 13, JAUNE, -1)
assert couleurs(image) == ["jaune", "bleu"], couleurs(image)
# La molécule est un groupe d'origamis voisins : un objet jaune loin du groupe est ignoré
image = feuille((JAUNE, 100), (BLEU, 200), (JAUNE, 300))
cv2.rectangle(image, (530, 390), (610, 470), JAUNE, -1)
assert couleurs(image) == ["jaune", "bleu", "jaune"], couleurs(image)
# Origamis un peu espacés (au plus 1 largeur d'origami entre deux) : même groupe
assert couleurs(feuille((JAUNE, 60), (BLEU, 210), (JAUNE, 360))) == ["jaune", "bleu", "jaune"]
# Posés en diagonale sur le carton (comme dans l'installation) : lus de gauche à droite
image = np.full((540, 960, 3), CARTON, np.uint8)
for x, y, couleur in ((40, 330, JAUNE), (230, 190, BLEU), (420, 40, JAUNE)):
    carre = cv2.boxPoints(((x + 90, y + 90), (170, 170), 25)).astype(np.int32)  # carrés un peu tournés
    cv2.fillPoly(image, [carre], couleur)
assert couleurs(image) == ["jaune", "bleu", "jaune"], couleurs(image)
assert couleurs(np.full((540, 960, 3), CARTON, np.uint8)) == []  # le carton seul : rien

# Chaque couleur connue est reconnue, et pas confondue avec les autres couleurs de la molécule
# (jaune orangé et orange sont trop proches pour être utilisés ensemble dans une même molécule)
for nom, bgr, autre_nom, autre_bgr in [("bleu", BLEU, "jaune", JAUNE), ("fuchsia", FUCHSIA, "bleu", BLEU),
                                       ("vert", VERT, "jaune", JAUNE), ("jaune", JAUNE, "fuchsia", FUCHSIA),
                                       ("orange", ORANGE, "rouge", ROUGE), ("rouge", ROUGE, "fuchsia", FUCHSIA),
                                       ("noir", NOIR, "rouge", ROUGE)]:
    molecule.ATTENDU[:] = [(nom, "X"), (autre_nom, "Y")]
    assert couleurs(feuille((bgr, 100), (autre_bgr, 200))) == [nom, autre_nom], (nom, couleurs(feuille((bgr, 100), (autre_bgr, 200))))
print("ok couleurs")

# La suite des tests utilise noir / rouge / noir (quelle que soit la molécule réglée dans molecule.py)
molecule.ATTENDU[:] = [("noir", "O"), ("rouge", "C"), ("noir", "O")]

# Détection : couleur et ordre de gauche à droite, peu importe l'ordre où on les a posés
assert couleurs(feuille()) == []
assert couleurs(feuille((NOIR, 100))) == ["noir"]
assert couleurs(feuille((NOIR, 340), (ROUGE, 220), (NOIR, 100))) == ["noir", "rouge", "noir"]
# Pas des cubes : un trait fin, un point minuscule, une grande bande sombre
image = feuille((ROUGE, 300))
cv2.line(image, (50, 50), (600, 60), NOIR, 4)
cv2.rectangle(image, (10, 400), (14, 404), NOIR, -1)
cv2.rectangle(image, (0, 0), (640, 120), NOIR, -1)
assert couleurs(image) == ["rouge"], couleurs(image)
print("ok détection")

# Étapes : en partant de la gauche
assert etapes_validees([]) == 0
assert etapes_validees(["noir"]) == 1
assert etapes_validees(["noir", "rouge"]) == 2
assert etapes_validees(["noir", "rouge", "noir"]) == 3
assert etapes_validees(["rouge", "noir"]) == 0
assert etapes_validees(["noir", "noir", "rouge"]) == 1

# Validation : il faut garder la bonne molécule un moment, puis ça reste réussi jusqu'à ce qu'on retire tout
v = Validation()
t = 1000.0
for _ in range(10):
    v.ajouter(["noir", "rouge"], t)
assert (v.etapes, v.reussi) == (2, False), (v.etapes, v.reussi)
for i in range(10):
    v.ajouter(["noir", "rouge", "noir"], t + i * 0.1)
assert v.etapes == 3 and not v.reussi            # pas encore : moins de SECONDES_POUR_VALIDER
v.ajouter(["noir", "rouge", "noir"], t + SECONDES_POUR_VALIDER + 1)
assert v.reussi, v.message
t += SECONDES_POUR_VALIDER + 2
v.ajouter(["noir"], t)                           # un cube bouge : toujours réussi
assert v.reussi
v.ajouter([], t + 1)
assert v.reussi                                  # retiré depuis peu : toujours réussi
v.ajouter([], t + SECONDES_SANS_CUBE_RESET + 0.5)
assert not v.reussi and v.etapes == 0            # tout retiré : on recommence

# Un cube en trop : 3 étapes bonnes mais pas réussi
v = Validation()
for i in range(30):
    v.ajouter(["noir", "rouge", "noir", "rouge"], 2000 + i * 0.1)
assert not v.reussi and v.message == "Il y a un cube en trop.", v.message
# Une image ratée au milieu ne fait pas clignoter les étapes (vote sur les dernières images)
v = Validation()
for i in range(8):
    v.ajouter(["noir", "rouge"], 3000 + i * 0.1)
v.ajouter([], 3001)
assert v.etapes == 2
print("ok validation")
molecule.ATTENDU[:] = MOLECULE_DU_PROJET
