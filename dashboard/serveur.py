"""Serveur du dashboard.
Lancer depuis la racine du projet :  .venv/bin/python dashboard/serveur.py
Puis ouvrir http://localhost:8000

Ce que les programmes envoient :
    POST /etat            {"nom": "Rover", "connecte": true, "mouvement": "AVANCE"}   (toutes les secondes)
                          (d'autres champs sont transmis tels quels à la page, ex. les étapes validées d'Atomes)
    WebSocket /ws         les ESP32 : même JSON que /etat, toutes les secondes. Le serveur renvoie
                          l'état de chaque appareil aux autres ESP32 connectés (ex. Disque -> Stèle).
    POST /image?nom=Rover  une image JPEG de leur caméra                             (~10 fois par seconde)
    POST /parole          {"nom": "Micro", "qui": "humain", "texte": "avance", "ordre": "AVANCE", "secondes": 1.0}
                          une ligne du dialogue : une phrase entendue et l'ordre compris (qui="humain"),
                          ou ce que fait le rover (qui="rover", ex. "▶ AVANCE 3 s", "■ stop")
    POST /journal         {"nom": "Micro", "ligne": "..."}   une ligne de journal, pour un programme lancé
                          depuis un terminal (ceux lancés par le bouton Lancer sont déjà lus par le serveur)
Ce que la page demande :
    GET  /etat            état des appareils + programmes lancés + journaux + les 30 dernières paroles
    GET  /dialogue?depuis=12   tout le dialogue depuis le lancement du serveur (lignes après la n°12)
    GET  /dialogue.txt    le même dialogue en texte, à télécharger
    GET  /cameras         les caméras branchées : [{"numero": "0", "nom": "iPhone 14"}, ...] (noms : Mac seulement)
    GET  /parabole/       les pages web des interactions (chapitre-1-science/parabole/), voir PAGES
    GET  /camera?nom=Rover la vidéo de la caméra
    GET  /flux?nom=Pinceau l'état d'un appareil en direct, dès qu'il change (pour le tableau du pinceau)
    GET  /ws.py           le client WebSocket des ESP32 (chapitre-3-philosophie/disque/ws.py), affiché sur la notice
    POST /lancer          {"nom": "Rover", "camera": "1"}   (boutons Lancer / Arrêter ; "camera" = choix de la page)
    POST /arreter         {"nom": "Rover"}
    POST /connecter       bouton « Connecter le serveur » : avant ça, les messages des appareils sont refusés
    POST /ordre           {"nom": "Pinceau", "ordre": "calibrer"}  transmis à l'ESP32 par sa connexion WebSocket

Rien à installer : uniquement la bibliothèque standard de Python.
"""
import base64, hashlib, json, os, platform, re, socket, subprocess, sys, threading, time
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
    "Rover": ["autre/rover/main.py", "0", "--sans-fenetre"],
    # --micro-du-mac : tant que le micro rouge de l'ESP32 ne marche pas. L'enlever pour repasser sur l'ESP32.
    "Micro": ["autre/micro/main.py", "--micro-du-mac"],
    # Chapitre 1 : la molécule de CO₂ en cubes de couleur. Même caméra que le rover : ne pas lancer les 2 en même temps.
    "Atomes": ["chapitre-1-science/atomes/main.py", "0", "--sans-fenetre"],
}

# Les interactions qui sont des pages web (pas de programme à lancer) : adresse -> dossier depuis la racine.
# Elles envoient elles-mêmes leur état (POST /etat) tant qu'elles sont ouvertes.
PAGES = {"/parabole": "chapitre-1-science/parabole"}

etats = {}     # nom de l'appareil -> son dernier état + l'heure où on l'a reçu
en_cours = {}  # nom de l'appareil -> le programme lancé depuis le dashboard
images = {}    # nom de l'appareil -> la dernière image de sa caméra (JPEG)
journaux = {}  # "serveur" ou nom de l'appareil -> ses dernières lignes de log
ouvert = False  # passe à True avec le bouton « Connecter le serveur »
clients = {}    # nom de l'ESP32 -> sa connexion WebSocket
verrou = threading.Lock()  # un seul envoi WebSocket à la fois
paroles = deque(maxlen=5000)  # le dialogue : ce que le micro a entendu + ce que le rover a fait (numérotés)
numero_parole = 0


def adresse_ip():
    """L'IP de ce PC sur le Wi-Fi : celle à mettre dans SERVEUR des ESP32."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))  # n'envoie rien : demande juste au système quelle carte réseau il utiliserait
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def noter(source, texte):
    """Ajoute une ligne au journal (visible sur le dashboard) et l'affiche dans le terminal."""
    ligne = time.strftime("%H:%M:%S") + "  " + texte
    journaux.setdefault(source, deque(maxlen=200)).append(ligne)
    print(f"[{source}] {ligne}", flush=True)


cameras_connues = {"liste": [], "heure": 0}


def lister_cameras():
    """Les caméras du Mac, avec le numéro qu'OpenCV leur donne (0, 1...) et leur nom.
    OpenCV les numérote dans l'ordre de leur identifiant unique : on trie pareil.
    Ailleurs que sur Mac (ou en cas d'erreur) : liste vide, la page propose alors 0, 1, 2."""
    if platform.system() != "Darwin":
        return []
    if time.time() - cameras_connues["heure"] < 5:  # system_profiler prend ~0,3 s : on garde la réponse 5 s
        return cameras_connues["liste"]
    try:
        sortie = subprocess.run(["system_profiler", "SPCameraDataType", "-json"],
                                capture_output=True, text=True, timeout=5).stdout
        cameras = sorted(json.loads(sortie).get("SPCameraDataType", []), key=lambda c: c.get("spcamera_unique-id", ""))
    except (OSError, ValueError, subprocess.SubprocessError):
        cameras = []
    liste = []
    for numero, camera in enumerate(cameras):
        nom = camera.get("_name", "?")
        # « Caméra de « iPhone 14 » » -> « iPhone 14 », « Caméra FaceTime HD » -> « FaceTime HD » (en anglais : Camera)
        nom = re.sub(r"^(Caméra|Camera)\s+(de\s+|du\s+|d’|d')?", "", nom).strip("«» \u00a0\u202f“”\"")
        liste.append({"numero": str(numero), "nom": nom})
    cameras_connues.update(liste=liste, heure=time.time())
    return liste


def programme_tourne(nom):
    programme = en_cours.get(nom)
    return programme is not None and programme.poll() is None


def lire_sortie(nom, programme):
    """Recopie tout ce qu'affiche le programme dans son journal, tant qu'il tourne."""
    for ligne in programme.stdout:
        noter(nom, ligne.rstrip())
    code = programme.wait()
    noter("serveur", f"{nom} s'est arrêté (code {code})")
    if en_cours.get(nom) is not programme:
        return  # déjà relancé (changement de caméra) : le journal est celui du nouveau programme
    if getattr(programme, "arret_demande", False):
        noter(nom, "■ arrêté depuis le dashboard")
    else:  # la page affiche alors les dernières lignes : elles disent pourquoi (caméra refusée...)
        noter(nom, f"✘ le programme s'est arrêté tout seul (code {code})")


def avec_camera(arguments, camera):
    """Remplace le numéro de caméra de PROGRAMMES (le 1er argument qui est un nombre) par celui choisi sur la page."""
    camera = str(camera or "")
    if not (camera.isdigit() and len(camera) <= 2):
        return arguments
    return [camera if a.isdigit() else a for a in arguments]


def lancer(nom, camera=None):
    if programme_tourne(nom):
        return
    arguments = avec_camera(PROGRAMMES[nom], camera)
    journaux[nom] = deque(maxlen=200)  # journal tout neuf à chaque lancement
    # sys.executable = le Python du .venv (celui qui a lancé ce serveur) ; -u = lignes envoyées tout de suite
    en_cours[nom] = subprocess.Popen(
        [sys.executable, "-u", *arguments], cwd=RACINE,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding="utf-8", errors="replace",
        # COSMOGONIE_DASHBOARD : le programme sait qu'on lit déjà son journal (il ne l'envoie pas en double)
        env={**os.environ, "PYTHONIOENCODING": "utf-8", "COSMOGONIE_DASHBOARD": "1"},
    )
    threading.Thread(target=lire_sortie, args=(nom, en_cours[nom]), daemon=True).start()
    noter("serveur", f"{nom} lancé : {' '.join(arguments)}")


def arreter(nom):
    if programme_tourne(nom):
        noter("serveur", f"Arrêt de {nom} demandé")
        en_cours[nom].arret_demande = True  # pas un plantage : la page affichera « Caméra éteinte »
        en_cours[nom].terminate()  # le rover coupe ses moteurs tout seul quand il ne reçoit plus d'ordres
        en_cours[nom].wait(timeout=5)
    etats.pop(nom, None)   # oublie son dernier message : la page affiche « arrêté » tout de suite
    images.pop(nom, None)


def ws_lire(fichier):
    """Lit un message WebSocket envoyé par un ESP32. None = connexion fermée."""
    entete = fichier.read(2)
    if len(entete) < 2 or entete[0] & 0x0F == 8:  # 8 = « je ferme »
        return None
    taille = entete[1] & 0x7F
    if taille == 126:
        taille = int.from_bytes(fichier.read(2), "big")
    elif taille == 127:
        return None  # message énorme : refusé
    masque = fichier.read(4) if entete[1] & 0x80 else bytes(4)
    return bytes(b ^ masque[i % 4] for i, b in enumerate(fichier.read(taille)))


def ws_envoyer(gestionnaire, donnees):
    """Envoie un message JSON à un ESP32 (sans masque : seul le client masque)."""
    corps = json.dumps(donnees, ensure_ascii=False).encode()
    taille = bytes([len(corps)]) if len(corps) < 126 else bytes([126]) + len(corps).to_bytes(2, "big")
    with verrou:
        gestionnaire.wfile.write(bytes([0x81]) + taille + corps)


def diffuser(nom, donnees):
    """Transmet l'état d'un appareil à tous les autres ESP32 connectés."""
    for autre, gestionnaire in list(clients.items()):
        if autre != nom:
            try:
                ws_envoyer(gestionnaire, {"nom": nom, **donnees})
            except OSError:
                pass  # sa propre boucle s'occupera de la déconnexion


class Gestionnaire(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=DOSSIER, **kwargs)  # sert les fichiers du dossier dashboard

    # .m4a (sons de Parabole) : type annoncé explicitement, certains systèmes ne le connaissent pas
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map, ".m4a": "audio/mp4"}

    def translate_path(self, path):
        """/parabole/... -> les fichiers de chapitre-1-science/parabole/ (et pas ceux du dashboard)."""
        chemin = urlparse(path).path
        for adresse, dossier in PAGES.items():
            if chemin == adresse or chemin.startswith(adresse + "/"):
                dashboard, self.directory = self.directory, os.path.join(RACINE, dossier)
                try:
                    return super().translate_path(path[len(adresse):] or "/")
                finally:
                    self.directory = dashboard
        return super().translate_path(path)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/etat":
            self.envoyer_etat()
        elif url.path == "/ws":
            self.websocket()
        elif url.path == "/dialogue":
            depuis = parse_qs(url.query).get("depuis", ["0"])[0]
            depuis = int(depuis) if depuis.isdigit() else 0
            self.repondre({"paroles": [p for p in paroles if p["numero"] > depuis]})
        elif url.path == "/dialogue.txt":
            self.envoyer_dialogue_texte()
        elif url.path == "/cameras":
            self.repondre({"cameras": lister_cameras()})
        elif url.path == "/ws.py":  # la notice affiche le vrai fichier : jamais de copie pas à jour
            with open(os.path.join(RACINE, "chapitre-3-philosophie", "disque", "ws.py"), "rb") as f:
                corps = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(corps)))
            self.end_headers()
            self.wfile.write(corps)
        elif url.path == "/camera":
            self.envoyer_video(parse_qs(url.query).get("nom", [""])[0])
        elif url.path == "/flux":
            self.envoyer_flux(parse_qs(url.query).get("nom", [""])[0])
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

        if url.path == "/connecter":
            if self.headers.get("X-Cosmogonie") != "1":  # seule la page du dashboard peut le faire
                return self.send_error(403)
            global ouvert
            ouvert = True
            noter("serveur", f"Serveur connecté : les appareils envoient à http://{adresse_ip()}:{PORT}")
            return self.repondre({"ok": True})
        if url.path in ("/etat", "/image", "/parole", "/journal") and not ouvert:
            return self.send_error(503, "Serveur pas encore connecte (bouton sur le dashboard)")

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
        elif url.path == "/parole":
            global numero_parole
            numero_parole += 1
            qui = "rover" if donnees.get("qui") == "rover" else "humain"
            paroles.append({"numero": numero_parole, "heure": time.strftime("%H:%M:%S"), "nom": nom, "qui": qui,
                            "texte": str(donnees.get("texte", "")), "ordre": donnees.get("ordre"),
                            "secondes": donnees.get("secondes")})
        elif url.path == "/journal":
            noter(nom, str(donnees.get("ligne", "")))
        elif url.path in ("/lancer", "/arreter") and nom in PROGRAMMES:
            # Seule la page du dashboard envoie cet en-tête : un autre site ne peut pas lancer de programme
            if self.headers.get("X-Cosmogonie") != "1":
                return self.send_error(403)
            lancer(nom, donnees.get("camera")) if url.path == "/lancer" else arreter(nom)
        elif url.path == "/ordre":
            if self.headers.get("X-Cosmogonie") != "1":  # seule la page du dashboard peut donner des ordres
                return self.send_error(403)
            if nom not in clients:
                return self.send_error(404, "Appareil pas connecte")
            try:
                ws_envoyer(clients[nom], {"ordre": str(donnees.get("ordre"))})
            except OSError:
                return self.send_error(503, "Appareil injoignable")
            noter("serveur", f"Ordre « {donnees.get('ordre')} » envoyé à {nom}")
        else:
            return self.send_error(404)
        self.repondre({"ok": True})

    def websocket(self):
        """Un ESP32 reste connecté ici : chaque message = son nouvel état."""
        if not ouvert:
            return self.send_error(503, "Serveur pas encore connecte (bouton sur le dashboard)")
        cle = self.headers.get("Sec-WebSocket-Key")
        if not cle:
            return self.send_error(400)
        self.send_response(101)
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", base64.b64encode(hashlib.sha1(
            (cle + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode())
        self.end_headers()
        self.close_connection = True
        self.connection.settimeout(5)  # l'ESP32 parle toutes les secondes : 5 s de silence = débranché

        nom = None
        try:
            while (message := ws_lire(self.rfile)) is not None:
                try:
                    donnees = json.loads(message)
                    nouveau = str(donnees.pop("nom"))
                except (ValueError, KeyError, AttributeError, TypeError):
                    noter("serveur", "Message WebSocket invalide")
                    continue
                if nom is None:
                    nom = nouveau
                    clients[nom] = self
                    noter("serveur", f"ESP32 connecté : {nom} ({self.client_address[0]})")
                    for autre, etat in list(etats.items()):  # il reçoit tout de suite l'état des autres
                        if autre != nom:
                            ws_envoyer(self, {"nom": autre, **etat["donnees"]})
                etats[nom] = {"donnees": donnees, "recu": time.time()}
                diffuser(nom, donnees)
        except OSError:
            pass  # débranché, Wi-Fi coupé, ou 5 s sans nouvelles
        if nom:
            clients.pop(nom, None)
            etats.pop(nom, None)
            noter("serveur", f"ESP32 déconnecté : {nom}")
            diffuser(nom, {"connecte": False})

    def envoyer_etat(self):
        maintenant = time.time()
        appareils = {}
        for nom, etat in etats.items():
            appareils[nom] = {**etat["donnees"], "secondes": round(maintenant - etat["recu"], 1)}
        self.repondre({
            "ouvert": ouvert,
            "adresse": f"{adresse_ip()}:{PORT}",
            "appareils": appareils,
            "programmes": {nom: programme_tourne(nom) for nom in PROGRAMMES},
            "journaux": {source: list(lignes) for source, lignes in journaux.items()},
            "paroles": list(paroles)[-30:],
        })

    def envoyer_dialogue_texte(self):
        lignes = []
        for p in paroles:
            if p["qui"] == "rover":
                lignes.append(f"{p['heure']}      rover : {p['texte']}")
            else:
                lignes.append(f"{p['heure']}  « {p['texte']} »  ->  {p['ordre'] or 'pas d’ordre'}")
        corps = ("\n".join(lignes) + "\n").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Disposition", 'attachment; filename="dialogue.txt"')
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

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

    def envoyer_flux(self, nom):
        """« Server-Sent Events » : chaque nouvel état de l'appareil part tout de suite vers la page."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)  # chaque position part tout de suite
        dernier = None
        attente = 0
        try:
            while True:
                etat = etats.get(nom)
                if etat is not None and etat is not dernier:
                    self.wfile.write(b"data: " + json.dumps(etat["donnees"]).encode() + b"\n\n")
                    dernier = etat
                    attente = 0
                elif attente >= 100:  # rien depuis 2 s : une ligne vide, pour voir si la page est encore ouverte
                    self.wfile.write(b": rien\n\n")
                    attente = 0
                attente += 1
                time.sleep(0.02)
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
    # "0.0.0.0" : joignable depuis le Wi-Fi, pour les ESP32.
    # ponytail: pas de mot de passe, n'importe qui sur le même Wi-Fi peut envoyer des états. À ajouter si le réseau est public.
    serveur = ThreadingHTTPServer(("0.0.0.0", PORT), Gestionnaire)
    noter("serveur", f"Dashboard prêt : http://localhost:{PORT}   (Ctrl+C pour arrêter)")
    try:
        serveur.serve_forever()
    except KeyboardInterrupt:
        for nom in PROGRAMMES:  # on arrête aussi les programmes lancés depuis le dashboard
            arreter(nom)
