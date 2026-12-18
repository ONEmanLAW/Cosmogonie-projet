"""Trouver les cubes (nos origamis en papier coloré) dans une image, et vérifier qu'ils forment la bonne molécule.
Pas d'IA lourde : c'est la couleur qui compte, OpenCV la reconnaît instantanément et sans rien télécharger.

Comment on trouve un origami :
  1. chaque pixel est comparé aux réglages de sa couleur (COULEURS) ;
  2. on efface les petites taches (un reflet sur la peau, un bout de vêtement...) ;
  3. on garde les grandes zones d'un seul tenant, à peu près rondes ou carrées ;
  4. la molécule est un groupe d'origamis voisins (en ligne, ou en diagonale comme sur le carton) : on garde
     le plus grand groupe (un objet isolé de la même couleur est ignoré). L'ordre lu est de gauche à droite.

Tous les réglages sont ici, en haut du fichier. Pour voir ce qui est reconnu comme jaune ou bleu :
MONTRER_COULEURS en haut de chapitre-1-science/atomes/main.py (les pixels reconnus sont coloriés sur l'image de la caméra).
"""
import time
from collections import Counter, deque
import cv2
import numpy as np

# La molécule à construire, de gauche à droite : (couleur du cube, atome qu'il représente).
# En chimie, on dessine le carbone en noir et l'oxygène en rouge. Nos cubes : bleu à la place du noir,
# jaune orangé à la place du rouge. Donc CO₂ (O=C=O) = jaune / bleu au milieu / jaune.
# Les couleurs doivent exister dans COULEURS ci-dessous.
MOLECULE = "CO₂"
ATTENDU = [("jaune", "O"), ("bleu", "C"), ("jaune", "O")]

# Les couleurs qu'on sait reconnaître. Seules celles utilisées dans ATTENDU sont cherchées dans l'image.
# Chaque couleur = des plages (minimum, maximum) sur ces mesures d'un pixel :
#   H = teinte 0-180 (le tour des couleurs : 0 rouge, 15 orange, 30 jaune, 60 vert, 100 bleu, 150 violet, 180 rouge)
#   S = saturation 0-255 (0 = gris, 255 = couleur franche)        V = luminosité 0-255 (0 = noir)
#   L = clarté 0-255   a = du vert (bas) au rouge (haut)   b = du bleu (bas) au jaune (haut)   (128 = neutre)
#   "affichage" = la couleur du rond sur le schéma du dashboard.
# H accepte une liste de plages (le rouge est aux 2 bouts du tour : [(0, 10), (170, 180)]).
# Un origami pas reconnu ? Élargis ses plages. Des faux origamis ? Resserre-les.
COULEURS = {
    # Jaune et bleu : mesurés dans l'installation finale (iPhone qui filme d'en haut des carrés de papier
    # posés sur un carton kraft, décembre 2026).
    # Jaune orangé : H 20-22, S 136-155, V 215-248, b 177-180.
    # Le carton kraft est écarté de 3 façons : moins saturé (S 80-100), plus sombre (V 110-145), moins jaune (b ~143).
    # Un plafond blanc en lumière chaude (S ~130, b 160-165) : écarté par b.
    "jaune":   {"H": (14, 30), "S": (110, 255), "V": (150, 255), "b": (168, 255), "affichage": "#f5a623"},
    # Bleu : H 103-104, S ~255, V ~207.
    "bleu":    {"H": (88, 125), "S": (130, 255), "V": (60, 255), "affichage": "#1e88c8"},
    # Les autres : réglages de départ, pas encore mesurés sur de vrais papiers.
    "rouge":   {"H": [(0, 10), (170, 180)], "S": (110, 255), "V": (70, 255), "affichage": "#dd3333"},
    "fuchsia": {"H": (135, 175), "S": (50, 255), "V": (110, 255), "affichage": "#f06ab4"},
    "vert":    {"H": (38, 85), "S": (70, 255), "V": (40, 255), "affichage": "#3bb54a"},
    "orange":  {"H": (10, 22), "S": (120, 255), "V": (100, 255), "affichage": "#f08a24"},
    "noir":    {"V": (0, 70), "affichage": "#1a1a1a"},  # attention aux ombres et aux cheveux
}

# Forme et taille d'un origami (en part de l'image, 0.004 = 0,4 %)
TAILLE_MIN = 0.006        # plus petit = une tache, pas un origami (tenu devant soi : 1 à 3 %)
TAILLE_MAX = 0.25         # plus grand = un mur, un pull...
TAILLE_RELATIVE_MIN = 0.3  # au moins 30 % du plus gros origami vu (un reflet sur le front est bien plus petit)
COMPACITE_MIN = 0.7       # la zone remplit au moins 70 % de son contour « élastique » (une main avec ses doigts : non)
PROPORTION_MAX = 2.2      # pas plus de 2,2 fois plus large que haut (ou l'inverse)
NETTOYAGE = 0.02          # taille des petites taches effacées, en part de la largeur de l'image
LARGEUR_ANALYSE = 640     # l'image est réduite à cette largeur avant l'analyse (plus rapide, mêmes résultats)

ECART_MAX = 1.0           # deux origamis voisins : écart au plus 1 taille d'origami (collés = 0)

# Validation
SECONDES_POUR_VALIDER = 1.5    # la bonne molécule doit rester visible ce temps-là
SECONDES_SANS_CUBE_RESET = 3   # plus aucun cube pendant ce temps = on recommence (visiteur suivant)
IMAGES_DE_VOTE = 8             # on lisse sur les dernières images (évite que ça clignote)

_inconnues = [c for c, _ in ATTENDU if c not in COULEURS]
if _inconnues:
    raise SystemExit(f"Couleur inconnue dans ATTENDU : {', '.join(_inconnues)}. Couleurs possibles : {', '.join(COULEURS)}.")


def masques_couleurs(image):
    """Pour chaque couleur de la molécule : les pixels qui ont cette couleur (tableau de vrai/faux).
    image = une image BGR déjà réduite. Rien n'est nettoyé ici : c'est ce que montre MONTRER_COULEURS."""
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(image, cv2.COLOR_BGR2LAB)
    mesures = {"H": hsv[..., 0], "S": hsv[..., 1], "V": hsv[..., 2], "L": lab[..., 0], "a": lab[..., 1], "b": lab[..., 2]}
    masques = {}
    for couleur in dict.fromkeys(c for c, _ in ATTENDU):  # seulement les couleurs de la molécule
        masque = np.ones(image.shape[:2], bool)
        for mesure, plages in COULEURS[couleur].items():
            if mesure not in mesures:
                continue  # "affichage"
            dans_une_plage = np.zeros(image.shape[:2], bool)
            for minimum, maximum in (plages if isinstance(plages, list) else [plages]):
                dans_une_plage |= (mesures[mesure] >= minimum) & (mesures[mesure] <= maximum)
            masque &= dans_une_plage
        masques[couleur] = masque
    return masques


def reduire(image):
    """L'image réduite à LARGEUR_ANALYSE et un peu floutée (le grain de la caméra), et le facteur de réduction."""
    facteur = LARGEUR_ANALYSE / image.shape[1]
    petite = cv2.resize(image, (LARGEUR_ANALYSE, round(image.shape[0] * facteur)), interpolation=cv2.INTER_AREA)
    return cv2.GaussianBlur(petite, (5, 5), 0), facteur


def trouver_cubes(image):
    """image = une image BGR (OpenCV). Renvoie les origamis de gauche à droite :
    [{"couleur": "jaune", "x": ..., "y": ..., "l": ..., "h": ...}, ...] (x, y = coin haut-gauche, en pixels de l'image)."""
    petite, facteur = reduire(image)
    largeur = petite.shape[1]
    surface = petite.shape[0] * largeur
    taille = max(3, int(NETTOYAGE * largeur) | 1)
    noyau = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (taille, taille))
    candidats = []
    for couleur, masque in masques_couleurs(petite).items():
        masque = masque.astype(np.uint8) * 255
        masque = cv2.morphologyEx(masque, cv2.MORPH_OPEN, noyau)   # efface les petites taches, coupe les doigts
        masque = cv2.morphologyEx(masque, cv2.MORPH_CLOSE, noyau)  # bouche les trous (plis, ombres du papier)
        contours, _ = cv2.findContours(masque, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for contour in contours:
            aire = cv2.contourArea(contour)
            x, y, l, h = cv2.boundingRect(contour)
            if not TAILLE_MIN * surface <= aire <= TAILLE_MAX * surface:
                continue
            if max(l, h) / min(l, h) > PROPORTION_MAX:
                continue
            if aire / max(cv2.contourArea(cv2.convexHull(contour)), 1) < COMPACITE_MIN:
                continue
            candidats.append({"couleur": couleur, "x": x, "y": y, "l": l, "h": h, "aire": aire})

    # Les origamis de la molécule forment un groupe : voisins (en ligne ou en diagonale), de tailles proches.
    # On garde le plus grand groupe ; le reste (un objet isolé...) est ignoré.
    rangees = []
    for depart in candidats:
        if any(depart in rangee for rangee in rangees):
            continue
        rangee, a_voir = [depart], [depart]
        while a_voir:
            courant = a_voir.pop()
            for autre in candidats:
                if autre not in rangee and cote_a_cote(courant, autre):
                    rangee.append(autre)
                    a_voir.append(autre)
        rangees.append(rangee)
    if not rangees:
        return []
    meilleure = max(rangees, key=lambda r: (len(r), sum(c["aire"] for c in r)))
    plus_gros = max(c["aire"] for c in meilleure)
    cubes = [{"couleur": c["couleur"], "x": round(c["x"] / facteur), "y": round(c["y"] / facteur),
              "l": round(c["l"] / facteur), "h": round(c["h"] / facteur)}
             for c in meilleure if c["aire"] >= TAILLE_RELATIVE_MIN * plus_gros]
    return sorted(cubes, key=lambda c: c["x"] + c["l"] / 2)


def cote_a_cote(a, b):
    """Deux origamis voisins dans la molécule : presque collés (dans n'importe quelle direction, diagonale comprise)
    et de tailles proches."""
    ecart_x = max(a["x"], b["x"]) - min(a["x"] + a["l"], b["x"] + b["l"])  # négatif = ils se chevauchent
    ecart_y = max(a["y"], b["y"]) - min(a["y"] + a["h"], b["y"] + b["h"])
    taille = min(a["l"], a["h"], b["l"], b["h"])
    return max(ecart_x, ecart_y) <= ECART_MAX * taille and 0.33 <= a["aire"] / b["aire"] <= 3


def etapes_validees(couleurs):
    """couleurs = les cubes vus, de gauche à droite, ex. ["jaune", "bleu"].
    Renvoie combien d'étapes sont bonnes, en partant de la gauche (0 à len(ATTENDU))."""
    n = 0
    for vue, (attendue, _) in zip(couleurs, ATTENDU):
        if vue != attendue:
            break
        n += 1
    return n


class Validation:
    """Suit les cubes image après image : étapes validées (lissées), puis « réussi » si la molécule
    reste complète SECONDES_POUR_VALIDER. Une fois réussi, ça le reste jusqu'à ce qu'on retire tous les cubes."""

    def __init__(self):
        self.votes = deque(maxlen=IMAGES_DE_VOTE)
        self.etapes = 0
        self.reussi = False
        self.complet_depuis = None
        self.dernier_cube_vu = time.time()
        self.message = "Pose les cubes devant la caméra."

    def ajouter(self, couleurs, maintenant=None):
        maintenant = time.time() if maintenant is None else maintenant
        if couleurs:
            self.dernier_cube_vu = maintenant
        elif self.reussi and maintenant - self.dernier_cube_vu > SECONDES_SANS_CUBE_RESET:
            self.__init__()  # tout retiré : prêt pour le visiteur suivant
            self.dernier_cube_vu = maintenant
            return

        complet = list(couleurs) == [c for c, _ in ATTENDU]
        self.votes.append((etapes_validees(couleurs), complet, len(couleurs)))
        (self.etapes, complet, nombre), _ = Counter(self.votes).most_common(1)[0]

        if self.reussi:
            return
        if complet:
            self.complet_depuis = self.complet_depuis or maintenant
            if maintenant - self.complet_depuis >= SECONDES_POUR_VALIDER:
                self.reussi = True
                self.message = f"Bravo ! La molécule de {MOLECULE} est complète."
                return
            self.message = "Ne bouge plus…"
        else:
            self.complet_depuis = None
            self.message = self.conseil(nombre)

    def conseil(self, nombre):
        if nombre == 0:
            return "Pose les cubes devant la caméra."
        if self.etapes == len(ATTENDU):
            return "Il y a un cube en trop."
        couleur, atome = ATTENDU[self.etapes]
        return f"Étape {self.etapes + 1} : ajoute un cube {couleur} ({atome})" + (
            " juste à droite." if self.etapes else " à gauche.")
