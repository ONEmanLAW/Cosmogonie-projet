"""Comprendre une phrase et en tirer un ordre pour le rover.

    « stop », « attends », « ça suffit »...           -> STOP (toujours en premier : sécurité)
    « avance » / « recule »                           -> pendant DUREE_NORMALE secondes, puis arrêt tout seul
        + « un peu »                                  -> juste DUREE_UN_PEU seconde
        + « 3 secondes », « 50 centimètres », « 1 mètre » -> cette durée ou cette distance (distance : approximative)
        + « doucement » / « vite »                    -> plus lent / plus rapide
    « accélère », « plus vite », « ralentis »...      -> change la vitesse du mouvement en cours
    « continue », « encore »                          -> refait le dernier mouvement
    « tourne à gauche / à droite »                    -> virage de ANGLE_TOURNE (45°) ; « tourne » seul : à droite
    « quart de tour »                                 -> 90°
    « demi-tour »                                     -> 180°
    « encore un peu », « un peu plus », « légèrement » -> petit virage de ANGLE_UN_PEU (15°) dans le même sens

Plusieurs ordres dans une phrase (« tourne à gauche, puis avance 2 secondes, et fais demi-tour ») :
comprendre_suite() les rend tous, dans l'ordre. Un « stop » n'importe où annule tout le reste.

Tout se règle avec les nombres ci-dessous.
"""
import re, unicodedata
from dataclasses import dataclass, replace

# Virages : le rover tourne sur place d'un angle précis (en degrés), puis s'arrête
ANGLE_TOURNE = 45       # « tourne à gauche / à droite »
ANGLE_QUART = 90        # « quart de tour »
ANGLE_DEMI_TOUR = 180   # « demi-tour »
ANGLE_UN_PEU = 15       # « encore un peu »... (dans le sens du dernier virage)

# Avance / recule
VITESSE_LENTE, VITESSE_NORMALE, VITESSE_RAPIDE = 60, 120, 200  # sur 255 (120 = comme les gestes)
DUREE_NORMALE = 3       # secondes : « avance » tout court
DUREE_UN_PEU = 1        # secondes : « avance un peu »
DUREE_LIMITE = 10       # secondes : jamais plus d'un coup, même si on demande « avance 30 secondes »
# Pour « avance de 50 centimètres » : vitesse réelle du rover à la vitesse 120, À MESURER
# (faire « avance 2 secondes », mesurer la distance en cm, diviser par 2, et mettre le résultat ici)
CM_PAR_SECONDE_A_120 = 60

DELAI_ENCORE = 10       # secondes : « encore », « continue »... suivent le dernier ordre s'il date de moins que ça

# Les mots de chaque idée (sans accents, en minuscules, les tirets et apostrophes remplacés par des espaces)
MOTS = {
    "STOP":     ["stop", "arrete", "halte", "pause", "bouge plus", "stoppe", "attends", "freine", "ca suffit",
                 "immobile", "on s arrete"],
    "DEMI":     ["demi tour", "volte face", "retourne toi"],
    "QUART":    ["quart de tour"],
    "AVANCE":   ["avance", "en avant", "tout droit", "fonce", "va devant"],
    "RECULE":   ["recule", "en arriere", "marche arriere"],
    "TOURNE":   ["tourne", "pivote", "vire"],
    "LENT":     ["doucement", "lentement", "ralenti", "moins vite", "tranquille"],
    "RAPIDE":   ["vite", "rapidement", "accelere", "a fond"],
    "UN_PEU":   ["un peu", "legerement", "un poil", "un chouia"],
    "ENCORE":   ["encore", "continue", "un peu plus", "refais", "pareil"],
}
NOMBRES = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6, "sept": 7, "huit": 8,
           "neuf": 9, "dix": 10, "vingt": 20, "trente": 30, "cinquante": 50, "cent": 100}
# Ce qui sépare deux ordres dans une phrase : « puis », « et », « ensuite », une virgule, un point...
# (pas la virgule d'un nombre : « 1,5 mètre »)
SEPARATEURS = re.compile(r"\b(?:et puis|puis|ensuite|apres ca|apres|et)\b|[,.;!?](?!\d)")
MESURE = re.compile(r"(\d+(?:[.,]\d+)?|" + "|".join(NOMBRES) + r")\s*(secondes?|centimetres?|cm|metres?|m)\b")


@dataclass
class Ordre:
    action: str                 # "STOP", "AVANCE", "RECULE" ou "TOURNE"
    angle: int = 0              # TOURNE : en degrés, positif = à droite
    vitesse: int = VITESSE_NORMALE
    duree: float = DUREE_NORMALE  # AVANCE / RECULE : secondes avant l'arrêt tout seul

    def __str__(self):
        """Ce qui s'affiche dans le terminal et sur le dashboard."""
        if self.action == "STOP":
            return "STOP"
        if self.action == "TOURNE":
            return f"{'GAUCHE' if self.angle < 0 else 'DROITE'} {abs(self.angle)}°"
        allure = {VITESSE_LENTE: " doucement", VITESSE_RAPIDE: " vite"}.get(self.vitesse, "")
        return f"{self.action}{allure} {self.duree:g} s"

    def moteurs(self):
        """AVANCE / RECULE -> ordre moteurs pour rover.move : (roue gauche, vitesse, roue droite, vitesse)."""
        sens = 1 if self.action == "AVANCE" else 2
        return (sens, self.vitesse, sens, self.vitesse)


def sans_accents(texte):
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if unicodedata.category(c) != "Mn")


def duree_demandee(texte, vitesse):
    """« 3 secondes » -> 3 ; « 50 centimètres » / « 1 mètre » -> le temps pour les parcourir ; sinon None."""
    trouve = MESURE.search(texte)
    if not trouve:
        return None
    nombre, unite = trouve.groups()
    valeur = NOMBRES[nombre] if nombre in NOMBRES else float(nombre.replace(",", "."))
    if unite.startswith("s"):
        secondes = valeur
    else:
        centimetres = valeur * 100 if unite.startswith("m") else valeur
        secondes = centimetres / (CM_PAR_SECONDE_A_120 * vitesse / VITESSE_NORMALE)
    return round(min(secondes, DUREE_LIMITE), 1)


def comprendre(texte, dernier=None):
    """Cherche un ordre dans la phrase : renvoie un Ordre, ou None s'il n'y en a pas.
    dernier = l'ordre précédent s'il est récent (moins de DELAI_ENCORE s) : pour « encore », « plus vite »..."""
    texte = " " + sans_accents(texte).replace("-", " ").replace("'", " ") + " "
    dit = lambda idee: any(" " + mot in texte for mot in MOTS[idee])  # début de mot : « vite » pas dans « évite »
    signe = -1 if "gauche" in texte else 1 if "droite" in texte else None
    vitesse = VITESSE_LENTE if dit("LENT") else VITESSE_RAPIDE if dit("RAPIDE") else None

    if dit("STOP"):
        return Ordre("STOP")
    if dit("DEMI"):
        return Ordre("TOURNE", angle=(signe or 1) * ANGLE_DEMI_TOUR)
    if dit("QUART"):
        return Ordre("TOURNE", angle=(signe or 1) * ANGLE_QUART)

    # Avance / recule, avec leur vitesse et leur durée
    for action in ("AVANCE", "RECULE"):
        if dit(action):
            v = vitesse or VITESSE_NORMALE
            duree = duree_demandee(texte, v) or (DUREE_UN_PEU if dit("UN_PEU") else DUREE_NORMALE)
            return Ordre(action, vitesse=v, duree=duree)

    # Virages
    tourne = dit("TOURNE") or signe is not None
    if dit("UN_PEU") or (dit("ENCORE") and dernier and dernier.action == "TOURNE"):
        if tourne or (dernier and dernier.action == "TOURNE"):  # « tourne un peu », « encore un peu » après un virage
            sens = signe or (1 if not dernier or dernier.action != "TOURNE" or dernier.angle > 0 else -1)
            return Ordre("TOURNE", angle=sens * ANGLE_UN_PEU)
    if tourne:
        return Ordre("TOURNE", angle=(signe or 1) * ANGLE_TOURNE)

    # Sans verbe, après un mouvement : « plus vite », « encore », « continue »
    if dernier and dernier.action in ("AVANCE", "RECULE"):
        if vitesse:
            return replace(dernier, vitesse=vitesse)
        if dit("ENCORE"):
            return replace(dernier, duree=DUREE_UN_PEU if dit("UN_PEU") else dernier.duree)
    return None


def comprendre_suite(texte, dernier=None):
    """Tous les ordres de la phrase, dans l'ordre (liste vide s'il n'y en a pas).
    Un STOP n'importe où -> [STOP] tout seul : on ne garde rien de ce qui était demandé avec."""
    morceaux = [m.strip() for m in SEPARATEURS.split(sans_accents(texte).replace("-", " ").replace("'", " "))]
    ordres, precedent_texte = [], None
    for morceau in morceaux:
        if not morceau or morceau == precedent_texte:  # Whisper répète parfois un bout de phrase : une fois suffit
            continue
        precedent_texte = morceau
        ordre = comprendre(morceau, ordres[-1] if ordres else dernier)
        if ordre is None:
            continue
        if ordre.action == "STOP":
            return [ordre]
        ordres.append(ordre)
    return ordres
