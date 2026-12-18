"""Micro -> texte -> ordre pour le rover. Pour pouvoir « parler » au rover.
Écoute le micro de l'ESP32 (ou celui de l'ordinateur), découpe les phrases, les écrit avec l'IA Whisper
(hors ligne, en français), puis cherche les ordres dedans (AVANCE, RECULE, STOP, virages... : voir ordres.py).
Une phrase peut contenir plusieurs ordres à la suite : « tourne à gauche, puis avance 2 secondes ».
Par défaut, on affiche seulement les ordres : le rover ne bouge pas.

Lancer depuis la racine du projet :  .venv/bin/python autre/micro/main.py   (Ctrl+C pour quitter)
    --micro-du-mac     utiliser le micro de l'ordinateur même si l'ESP32 est branché
    --piloter-rover    le rover OBÉIT à la voix (Bluetooth). Le poser par terre, loin des bords, avant !
                       Les ordres sont exécutés un par un par pilote.py. Chaque mouvement s'arrête tout seul.
                       Le rover se met en pause dès qu'on parle (PAUSE_QUAND_ON_PARLE) : le « stop » est immédiat.
"""
import os, queue, signal, sys, threading, time
import numpy as np
import dashboard
from ordres import comprendre_suite, sans_accents, DELAI_ENCORE
from pilote import Pilote
from esp32 import FREQUENCE, ECHANTILLONS, ouvrir_micro

# Le rover s'arrête dès que quelqu'un COMMENCE à parler, sans attendre la fin de la phrase : un « stop »
# agit tout de suite. Si la phrase n'était pas un ordre, il reprend où il en était. False pour désactiver.
PAUSE_QUAND_ON_PARLE = True
MODELE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "whisper-small")
PAQUETS_PAR_SECONDE = FREQUENCE / ECHANTILLONS  # ~31

# Découpage des phrases : on parle quand le volume dépasse le bruit de fond
VOLUME_MINIMUM = 0.008    # en dessous, c'est forcément du silence
FOIS_LE_BRUIT = 2         # parler = au moins 2 fois plus fort que le bruit de fond
SILENCE_FIN = 0.6         # secondes de silence = fin de la phrase
AVANT_PHRASE = 0.2        # secondes gardées avant le début (sinon on coupe la 1re syllabe)
PHRASE_MIN, PHRASE_MAX = 0.15, 10  # en secondes : plus court = un bruit (« stop » dit vite fait ~0,2 s), plus long = on coupe

# Le vocabulaire du rover, donné à Whisper pour qu'il reconnaisse mieux ces mots
VOCABULAIRE = ("Rover, avance, recule, doucement, vite, un peu, 50 centimètres, 1 mètre, tourne à gauche, "
               "tourne à droite, quart de tour, demi-tour, encore un peu, continue, stop, arrête-toi.")
# Ce que Whisper « entend » parfois dans le silence (appris sur des sous-titres de films) : on l'ignore
HALLUCINATIONS = ["amara", "sous-titr", "merci d'avoir regarde", "abonnez-vous", "a bientot"]


def est_une_hallucination(texte):
    texte = sans_accents(texte)
    return not texte.strip(" .,!?") or any(mot in texte for mot in HALLUCINATIONS)


class DecoupeurDePhrases:
    """Reçoit le son paquet par paquet, rend une phrase entière (tableau numpy) quand on a fini de parler."""

    def __init__(self, quand_on_parle=None, quand_rien=None):
        """quand_on_parle() : appelé dès qu'une phrase commence. quand_rien() : la phrase n'était qu'un bruit."""
        self.quand_on_parle, self.quand_rien = quand_on_parle, quand_rien
        self.bruit = VOLUME_MINIMUM / FOIS_LE_BRUIT  # bruit de fond, appris en continu
        self.avant = []        # les derniers paquets avant qu'on parle
        self.phrase = []       # les paquets de la phrase en cours
        self.silencieux = 0    # paquets silencieux d'affilée depuis le début de la phrase

    def ajouter(self, paquet):
        volume = float(np.sqrt(np.mean(paquet ** 2)))
        parle = volume > max(VOLUME_MINIMUM, self.bruit * FOIS_LE_BRUIT)
        if not parle and not self.phrase:  # le bruit de fond suit lentement le volume quand personne ne parle
            self.bruit = 0.95 * self.bruit + 0.05 * volume

        if not self.phrase:
            self.avant = (self.avant + [paquet])[-int(AVANT_PHRASE * PAQUETS_PAR_SECONDE):]
            if parle:
                self.phrase, self.silencieux = list(self.avant), 0
                if self.quand_on_parle:
                    self.quand_on_parle()
            return None

        self.phrase.append(paquet)
        self.silencieux = 0 if parle else self.silencieux + 1
        fini = self.silencieux > SILENCE_FIN * PAQUETS_PAR_SECONDE
        if not fini and len(self.phrase) < PHRASE_MAX * PAQUETS_PAR_SECONDE:
            return None
        phrase, self.phrase, self.avant = self.phrase, [], []
        parole = len(phrase) - self.silencieux - int(AVANT_PHRASE * PAQUETS_PAR_SECONDE)
        if parole < PHRASE_MIN * PAQUETS_PAR_SECONDE:
            if self.quand_rien:
                self.quand_rien()
            return None  # trop court : un claquement, une porte...
        return np.concatenate(phrase)


# Ce qu'affiche la ligne « Micro » du dashboard (envoyé toutes les secondes, voir dashboard.py)
etat = {"ecoute": False, "ordre": "écoute", "rover": None}


def lire_etat():
    rover = etat["rover"]
    texte = etat["ordre"]
    if rover is not None:
        texte += " · pilote le rover" + ("" if rover.connected else " (rover déconnecté !)")
    return {"connecte": etat["ecoute"], "mouvement": texte}


def ecouter(micro, decoupeur, phrases):
    """Dans un thread à part : le son doit être lu sans arrêt, même pendant que Whisper réfléchit."""
    for paquet in micro.lire():
        phrase = decoupeur.ajouter(paquet)
        if phrase is not None:
            phrases.put(phrase)


def connecter_rover():
    """Le rover en Bluetooth (code de autre/rover/rover.py). Attend qu'il soit connecté."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "rover"))
    from rover import Rover
    rover = Rover()
    while not rover.connected:
        time.sleep(0.2)
    return rover


def raconter(texte):
    """Ce que fait le rover : dans le journal, dans le dialogue du dashboard, et sur la ligne « Micro »."""
    print("   rover :", texte, flush=True)
    dashboard.envoyer_parole(texte, qui="rover")
    etat["ordre"] = texte.lstrip("▶■⏸ ")


def charger_whisper(WhisperModel):
    """Sur un Mac récent : la puce graphique (« mps »), environ 3 fois plus rapide. Ailleurs : le processeur."""
    try:
        return WhisperModel(MODELE, device="mps", compute_type="float16"), "puce graphique du Mac"
    except Exception:
        return WhisperModel(MODELE, device="cpu", compute_type="int8"), "processeur"


def main():
    dashboard.recopier_le_terminal()
    dashboard.envoyer_etat_toutes_les_secondes(lire_etat)
    if not os.path.isfile(os.path.join(MODELE, "model.bin")):
        sys.exit("Modèle Whisper absent (autre/micro/whisper-small) : relance le script d'installation.")
    import ctranslate2, logging
    from faster_whisper import WhisperModel  # importé ici pour que test_micro.py n'ait pas besoin de l'IA
    ctranslate2.set_log_level(logging.ERROR)  # cache les conseils techniques de la bibliothèque dans le journal
    print("Chargement de l'IA Whisper...", flush=True)
    ia, ou = charger_whisper(WhisperModel)
    print("Whisper tourne sur :", ou, flush=True)
    rover = None
    if "--piloter-rover" in sys.argv:
        print("Connexion au rover en Bluetooth...", flush=True)
        rover = etat["rover"] = connecter_rover()

    try:
        ecouter_et_obeir(ia, Pilote(rover, raconter) if rover else None)
    finally:
        if rover:  # on quitte : le rover s'arrête
            rover.move = "STOP"
            time.sleep(0.3)  # laisse partir l'ordre « stop »


def ecouter_et_obeir(ia, pilote):
    dernier, heure_dernier = None, 0.0  # le dernier ordre (sauf STOP) : pour « encore », « plus vite »...
    pause = pilote and PAUSE_QUAND_ON_PARLE
    decoupeur = DecoupeurDePhrases(quand_on_parle=pilote.pause if pause else None,
                                   quand_rien=pilote.reprendre if pause else None)
    with ouvrir_micro("--micro-du-mac" in sys.argv) as micro:
        phrases = queue.Queue()
        threading.Thread(target=ecouter, args=(micro, decoupeur, phrases), daemon=True).start()
        etat["ecoute"] = True
        print("J'écoute ! Dis par exemple « avance », « tourne à gauche puis avance un peu », « stop ».", flush=True)
        while True:
            son = phrases.get()
            son = son * min(30, 0.9 / max(float(np.abs(son).max()), 1e-4))  # monte le volume (micro faible)
            debut = time.time()
            # beam_size=1 : la réponse la plus probable directement, sans comparer plusieurs pistes (plus rapide)
            morceaux, _ = ia.transcribe(son, language="fr", beam_size=1, initial_prompt=VOCABULAIRE,
                                        condition_on_previous_text=False, without_timestamps=True)
            texte = " ".join(m.text.strip() for m in morceaux if m.no_speech_prob < 0.6).strip()
            if est_une_hallucination(texte):
                if pilote:
                    pilote.reprendre()  # c'était du bruit : le rover reprend
                continue
            recent = dernier if time.time() - heure_dernier < DELAI_ENCORE else None
            ordres = comprendre_suite(texte, recent)
            if ordres and ordres[-1].action != "STOP":
                dernier, heure_dernier = ordres[-1], time.time()
            resume = " → ".join(str(o) for o in ordres) or None
            duree = time.time() - debut
            print(f"« {texte} »  ->  {resume or 'pas d’ordre'}   ({duree:.1f} s)", flush=True)
            dashboard.envoyer_parole(texte, resume, duree)
            if not pilote:
                etat["ordre"] = resume or "écoute"
            elif ordres:
                pilote.executer(ordres)
            else:
                pilote.reprendre()  # on parlait d'autre chose : le rover reprend où il en était


if __name__ == "__main__":
    # Le bouton Arrêter du dashboard envoie « terminate » : on sort proprement (l'ESP32 est remis à zéro)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        main()
    except KeyboardInterrupt:
        pass
