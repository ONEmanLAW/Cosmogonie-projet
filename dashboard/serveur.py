"""Serveur du dashboard.
Lancer depuis la racine du projet :  .venv/bin/python dashboard/serveur.py
Puis ouvrir http://localhost:8000

Ce que les programmes (le rover, plus tard les ESP32...) envoient :
    POST /etat            {"nom": "Rover", "connecte": true, "mouvement": "AVANCE"}   (toutes les secondes)
    POST /image?nom=Rover  une image JPEG de leur caméra                             (~10 fois par seconde)
Ce que la page demande :
    GET  /etat            état des appareils + programmes lancés + journaux
    GET  /camera?nom=Rover la vidéo de la caméra
    POST /lancer          {"nom": "Rover"}   (boutons Lancer / Arrêter)
    POST /arreter         {"nom": "Rover"}

Rien à installer : uniquement la bibliothèque standard de Python.
"""
import json, os, subprocess, sys, threading, time
from collections import deque
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

PORT = 8000
DOSSIER = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(DOSSIER)

# Les programmes qu'on peut lancer depuis le dashboard : nom de l'appareil -> commande.
# "0" = numéro de la caméra (0 = souvent celle du Mac, 1 = souvent celle branchée en USB).
# "--sans-fenetre" = pas de fenêtre caméra à part : l'image se voit sur le dashboard.
PROGRAMMES = {
    "Rover": ["rover/main.py", "0", "--sans-fenetre"],
}

etats = {}     # nom de l'appareil -> son dernier état + l'heure où on l'a reçu
en_cours = {}  # nom de l'appareil -> le programme lancé depuis le dashboard
images = {}    # nom de l'appareil -> la dernière image de sa caméra (JPEG)
journaux = {}  # "serveur" ou nom de l'appareil -> ses dernières lignes de log


def noter(source, texte):
    """Ajoute une ligne au journal (visible sur le dashboard) et l'affiche dans le terminal."""
    ligne = time.strftime("%H:%M:%S") + "  " + texte
    journaux.setdefault(source, deque(maxlen=200)).append(ligne)
    print(f"[{source}] {ligne}", flush=True)


def programme_tourne(nom):
    programme = en_cours.get(nom)
    return programme is not None and programme.poll() is None


def lire_sortie(nom, programme):
    """Recopie tout ce qu'affiche le programme dans son journal, tant qu'il tourne."""
    for ligne in programme.stdout:
        noter(nom, ligne.rstrip())
    noter("serveur", f"{nom} s'est arrêté (code {programme.wait()})")


def lancer(nom):
    if programme_tourne(nom):
        return
    journaux[nom] = deque(maxlen=200)  # journal tout neuf à chaque lancement
    # sys.executable = le Python du .venv (celui qui a lancé ce serveur) ; -u = lignes envoyées tout de suite
    en_cours[nom] = subprocess.Popen(
        [sys.executable, "-u", *PROGRAMMES[nom]], cwd=RACINE,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    threading.Thread(target=lire_sortie, args=(nom, en_cours[nom]), daemon=True).start()
    noter("serveur", f"{nom} lancé")


def arreter(nom):
    if programme_tourne(nom):
        noter("serveur", f"Arrêt de {nom} demandé")
        en_cours[nom].terminate()  # le rover coupe ses moteurs tout seul quand il ne reçoit plus d'ordres
        en_cours[nom].wait(timeout=5)
    etats.pop(nom, None)   # oublie son dernier message : la page affiche « arrêté » tout de suite
    images.pop(nom, None)


class Gestionnaire(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DOSSIER, **kwargs)  # sert les fichiers du dossier dashboard

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/etat":
            self.envoyer_etat()
        elif url.path == "/camera":
            self.envoyer_video(parse_qs(url.query).get("nom", [""])[0])
        else:
            super().do_GET()  # index.html, style.css, script.js...

    def do_POST(self):
        url = urlparse(self.path)
        try:
            longueur = int(self.headers.get("Content-Length", 0))
        except ValueError:
            return self.send_error(400)
        if longueur > 5_000_000:
            return self.send_error(413, "Trop gros")
        corps = self.rfile.read(longueur)

        if url.path == "/image":
            images[parse_qs(url.query).get("nom", [""])[0]] = corps
            return self.repondre({"ok": True})

        try:
            donnees = json.loads(corps)
            nom = str(donnees.pop("nom"))
        except (ValueError, KeyError, AttributeError, TypeError):
            noter("serveur", f"Message invalide reçu sur {url.path}")
            return self.send_error(400, "Il faut du JSON avec un champ \"nom\"")

        if url.path == "/etat":
            etats[nom] = {"donnees": donnees, "recu": time.time()}
        elif url.path in ("/lancer", "/arreter") and nom in PROGRAMMES:
            # Seule la page du dashboard envoie cet en-tête : un autre site ne peut pas lancer de programme
            if self.headers.get("X-Cosmogonie") != "1":
                return self.send_error(403)
            lancer(nom) if url.path == "/lancer" else arreter(nom)
        else:
            return self.send_error(404)
        self.repondre({"ok": True})

    def envoyer_etat(self):
        maintenant = time.time()
        appareils = {}
        for nom, etat in etats.items():
            appareils[nom] = {**etat["donnees"], "secondes": round(maintenant - etat["recu"], 1)}
        self.repondre({
            "appareils": appareils,
            "programmes": {nom: programme_tourne(nom) for nom in PROGRAMMES},
            "journaux": {source: list(lignes) for source, lignes in journaux.items()},
        })

    def envoyer_video(self, nom):
        """Vidéo « MJPEG » : on envoie chaque nouvelle image, le navigateur l'affiche dans une balise <img>."""
        self.send_response(200)
        self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=image")
        self.end_headers()
        derniere = None
        try:
            while True:
                image = images.get(nom)
                if image is not None and image is not derniere:
                    self.wfile.write(b"--image\r\nContent-Type: image/jpeg\r\nContent-Length: "
                                     + str(len(image)).encode() + b"\r\n\r\n" + image + b"\r\n")
                    derniere = image
                time.sleep(0.05)
        except (BrokenPipeError, ConnectionResetError):
            pass  # la page a été fermée

    def repondre(self, donnees):
        corps = json.dumps(donnees).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")  # le navigateur recharge toujours la dernière version des fichiers
        super().end_headers()

    def log_message(self, *args):
        pass  # sinon chaque requête s'affiche dans le terminal


if __name__ == "__main__":
    # ponytail: écoute seulement sur ce PC (127.0.0.1). Pour les ESP32 en Wi-Fi, passer à "0.0.0.0" (et ajouter un mot de passe).
    serveur = ThreadingHTTPServer(("127.0.0.1", PORT), Gestionnaire)
    noter("serveur", f"Dashboard prêt : http://localhost:{PORT}   (Ctrl+C pour arrêter)")
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        for nom in PROGRAMMES:  # on arrête aussi les programmes lancés depuis le dashboard
            arreter(nom)
