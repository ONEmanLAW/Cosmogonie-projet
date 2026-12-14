"""Serveur du dashboard.
Lancer depuis la racine du projet :  .venv/bin/python dashboard/serveur.py
Puis ouvrir http://localhost:8000

Les programmes (le rover, plus tard les ESP32...) envoient leur état ici :
    POST /etat      {"nom": "Rover", "connecte": true, "mouvement": "AVANCE"}
La page le relit chaque seconde :
    GET  /etat      {"appareils": {"Rover": {..., "secondes": 0.4}}, "programmes": {"Rover": true}}
"secondes" = temps depuis le dernier message : si ça monte, l'appareil ne répond plus.
"programmes" = ceux qu'on peut lancer depuis le dashboard (true = en train de tourner).
Les boutons de la page :
    POST /lancer    {"nom": "Rover"}
    POST /arreter   {"nom": "Rover"}

Rien à installer : uniquement la bibliothèque standard de Python.
"""
import json, os, subprocess, sys, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

PORT = 8000
DOSSIER = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(DOSSIER)

# Les programmes qu'on peut lancer depuis le dashboard : nom de l'appareil -> commande.
# Le "0" est le numéro de la caméra : 0 = souvent la caméra du Mac, 1 = souvent la caméra branchée en USB.
PROGRAMMES = {
    "Rover": ["rover/main.py", "0"],
}

etats = {}     # nom de l'appareil -> son dernier état + l'heure où on l'a reçu
en_cours = {}  # nom de l'appareil -> le programme lancé depuis le dashboard


def programme_tourne(nom):
    programme = en_cours.get(nom)
    return programme is not None and programme.poll() is None


def lancer(nom):
    if not programme_tourne(nom):
        # sys.executable = le Python du .venv, celui qui a lancé ce serveur.
        # Ce qu'affiche le programme apparaît dans le terminal du serveur.
        en_cours[nom] = subprocess.Popen([sys.executable, *PROGRAMMES[nom]], cwd=RACINE)


def arreter(nom):
    if programme_tourne(nom):
        en_cours[nom].terminate()  # le rover coupe ses moteurs tout seul quand il ne reçoit plus d'ordres
        en_cours[nom].wait(timeout=5)
    etats.pop(nom, None)  # oublie son dernier message : la page affiche « arrêté » tout de suite


class Gestionnaire(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DOSSIER, **kwargs)  # sert les fichiers du dossier dashboard

    def do_GET(self):
        if self.path != "/etat":
            return super().do_GET()  # index.html, style.css, script.js...
        maintenant = time.time()
        appareils = {}
        for nom, etat in etats.items():
            appareils[nom] = {**etat["donnees"], "secondes": round(maintenant - etat["recu"], 1)}
        programmes = {nom: programme_tourne(nom) for nom in PROGRAMMES}
        self.repondre({"appareils": appareils, "programmes": programmes})

    def do_POST(self):
        try:
            longueur = int(self.headers.get("Content-Length", 0))
            donnees = json.loads(self.rfile.read(longueur))
            nom = str(donnees.pop("nom"))
        except (ValueError, KeyError, AttributeError, TypeError):
            return self.send_error(400, "Il faut du JSON avec un champ \"nom\"")

        if self.path == "/etat":
            etats[nom] = {"donnees": donnees, "recu": time.time()}
        elif self.path in ("/lancer", "/arreter") and nom in PROGRAMMES:
            # Seule la page du dashboard envoie cet en-tête : un autre site ne peut pas lancer de programme
            if self.headers.get("X-Cosmogonie") != "1":
                return self.send_error(403)
            lancer(nom) if self.path == "/lancer" else arreter(nom)
        else:
            return self.send_error(404)
        self.repondre({"ok": True})

    def repondre(self, donnees):
        corps = json.dumps(donnees).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *args):
        pass  # sinon chaque requête s'affiche dans le terminal


if __name__ == "__main__":
    # ponytail: écoute seulement sur ce PC (127.0.0.1). Pour les ESP32 en Wi-Fi, passer à "0.0.0.0" (et ajouter un mot de passe).
    serveur = ThreadingHTTPServer(("127.0.0.1", PORT), Gestionnaire)
    print(f"Dashboard : http://localhost:{PORT}   (Ctrl+C pour arrêter)", flush=True)
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        for nom in PROGRAMMES:  # on arrête aussi les programmes lancés depuis le dashboard
            arreter(nom)
