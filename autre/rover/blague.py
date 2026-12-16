"""BLAGUE TEMPORAIRE : montrer 10 doigts -> le Mac parle avec l'accent du Sud.

POUR L'ENLEVER : supprimer ce fichier, le dossier autre/rover/sons-blague/,
et les 2 lignes marquées « BLAGUE » dans main.py.

Le vrai accent : mettre des fichiers audio (.mp3, .m4a, .wav) dans autre/rover/sons-blague/.
Un fichier au hasard est joué à chaque fois.
Tant que le dossier est vide : la voix du Mac lit les PHRASES (sans vrai accent, le Mac n'en a pas).
Marche seulement sur Mac (commandes « afplay » et « say ») : ailleurs, ça ne fait rien.
"""
import os, random, shutil, subprocess, time

DOSSIER_SONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sons-blague")
VOIX = "Thomas"   # voix française du Mac, utilisée seulement s'il n'y a pas de fichiers audio
ATTENTE = 6       # secondes minimum entre deux phrases, sinon il parle en boucle

PHRASES = [
    "Oh fan de chichourleu ! Dix doigts ! Tu veux me faireu un pastisseu ou quoi, peuchèreu ?",
    "Bonneu mèreu, regardeu-moi ce roveur, il va plus vite que le mistralleu !",
    "Ohhh, pétard, c'est le Big Bangueu, et moi j'ai même pas fini ma pétanqueu !",
    "Té, ranges-moi ces mains, tu vas nous fendre la tirelireu, collègueu !",
    "Allez zou ! On se calmeu, on est dans le Sud ici, on n'est pas pressés, hein !",
]

_derniere_fois = 0


def fichiers_audio():
    if not os.path.isdir(DOSSIER_SONS):
        return []
    return [os.path.join(DOSSIER_SONS, f) for f in sorted(os.listdir(DOSSIER_SONS))
            if f.lower().endswith((".mp3", ".m4a", ".wav", ".aiff"))]


def parler_si_dix_doigts(nombre_de_doigts):
    """Appelée à chaque image : joue une phrase au hasard quand on montre 10 doigts."""
    global _derniere_fois
    if nombre_de_doigts != 10 or time.time() - _derniere_fois < ATTENTE:
        return
    _derniere_fois = time.time()

    sons = fichiers_audio()
    if sons and shutil.which("afplay"):
        son = random.choice(sons)
        print("BLAGUE :", os.path.basename(son), flush=True)
        subprocess.Popen(["afplay", son])  # joue en arrière-plan : la caméra ne s'arrête pas
    elif shutil.which("say"):
        phrase = random.choice(PHRASES)
        print("BLAGUE :", phrase, flush=True)
        subprocess.Popen(["say", "-v", VOIX, phrase])
