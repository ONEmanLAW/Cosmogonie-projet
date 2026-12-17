"""Tout ce que le programme du micro envoie au dashboard (dashboard/serveur.py), pour que toute l'équipe le voie :
    - son état, toutes les secondes                          -> POST /etat
    - chaque phrase entendue + l'ordre compris               -> POST /parole
    - son journal (tout ce qu'il affiche), s'il a été lancé depuis un terminal et pas par le bouton Lancer
                                                             -> POST /journal
Si le dashboard n'est pas lancé, on ignore : le programme marche quand même.
"""
import json, os, queue, sys, threading, time, urllib.request

DASHBOARD = "http://127.0.0.1:8000"
NOM = "Micro"  # doit être le même nom que dans dashboard/donnees.js


def envoyer(chemin, donnees):
    requete = urllib.request.Request(DASHBOARD + chemin, data=json.dumps(donnees).encode(),
                                     headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(requete, timeout=0.5)
    except OSError:
        pass


def envoyer_parole(texte, ordre=None, secondes=None, qui="humain"):
    """Une ligne du dialogue : ce qu'on a dit (qui="humain") ou ce que fait le rover (qui="rover")."""
    envoyer("/parole", {"nom": NOM, "qui": qui, "texte": texte, "ordre": ordre,
                        "secondes": None if secondes is None else round(secondes, 1)})


def envoyer_etat_toutes_les_secondes(lire_etat):
    """lire_etat() renvoie {"connecte": ..., "mouvement": ...}. Tourne dans un thread à part."""
    def boucle():
        while True:
            envoyer("/etat", {"nom": NOM, **lire_etat()})
            time.sleep(1)
    threading.Thread(target=boucle, daemon=True).start()


class _Recopie:
    """Remplace sys.stdout / sys.stderr : écrit dans le terminal comme avant, et envoie chaque ligne au dashboard."""

    def __init__(self, terminal, lignes):
        self.terminal, self.lignes, self.debut = terminal, lignes, ""

    def write(self, texte):
        self.terminal.write(texte)
        self.debut += texte
        *finies, self.debut = self.debut.split("\n")
        for ligne in finies:
            if ligne.strip():
                self.lignes.put(ligne)
        return len(texte)

    def flush(self):
        self.terminal.flush()

    def __getattr__(self, nom):  # tout le reste (encoding, isatty...) : comme le vrai terminal
        return getattr(self.terminal, nom)


def recopier_le_terminal():
    """Lancé depuis un terminal : le journal part aussi sur le dashboard.
    Lancé par le bouton Lancer : rien à faire, le serveur lit déjà ce qu'affiche le programme."""
    if os.environ.get("COSMOGONIE_DASHBOARD") == "1":
        return
    lignes = queue.Queue()

    def boucle():
        while True:
            envoyer("/journal", {"nom": NOM, "ligne": lignes.get()})

    threading.Thread(target=boucle, daemon=True).start()
    sys.stdout = _Recopie(sys.stdout, lignes)
    sys.stderr = _Recopie(sys.stderr, lignes)
    print("(lancé depuis un terminal : ce journal est aussi envoyé au dashboard)", flush=True)
