# Petit client WebSocket vers le serveur du dashboard.
#   connexion = Connexion("Disque")      -> se connecte (erreur OSError si le serveur ne répond pas)
#   connexion.envoyer({"ferme": True})   -> envoie un état (le nom est ajouté tout seul)
#   connexion.recevoir()                 -> le prochain message reçu (dict), ou None s'il n'y a rien
import socket, json, os, select, binascii

SERVEUR = "192.168.10.226"  # l'IP affichée sur le dashboard. Même fichier dans disque/ et stele/ : change les deux.
PORT = 8000


class Connexion:
    def __init__(self, nom):
        self.nom = nom
        self.s = socket.socket()
        self.s.settimeout(5)
        try:
            self.s.connect(socket.getaddrinfo(SERVEUR, PORT)[0][-1])
            cle = binascii.b2a_base64(os.urandom(16)).strip().decode()
            self.s.write("GET /ws HTTP/1.1\r\nHost: %s:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                         "Sec-WebSocket-Key: %s\r\nSec-WebSocket-Version: 13\r\n\r\n" % (SERVEUR, PORT, cle))
            reponse = self.s.readline()
            if b" 101 " not in reponse:  # 503 = pas encore cliqué sur « Connecter le serveur »
                raise OSError("refusé : " + str(reponse.strip()))
            while self.s.readline() not in (b"\r\n", b""):  # saute le reste de la réponse
                pass
        except OSError:
            self.s.close()
            raise
        self.attente = select.poll()
        self.attente.register(self.s, select.POLLIN)

    def envoyer(self, donnees):
        donnees["nom"] = self.nom
        corps = json.dumps(donnees).encode()
        n = len(corps)
        masque = os.urandom(4)  # obligatoire dans le sens ESP32 -> serveur
        entete = bytes([0x81, 0x80 | n]) if n < 126 else bytes([0x81, 0x80 | 126, n >> 8, n & 0xFF])
        self.s.write(entete + masque + bytes(b ^ masque[i % 4] for i, b in enumerate(corps)))

    def recevoir(self):
        if not self.attente.poll(0):
            return None
        entete = self.s.read(2)
        if not entete or len(entete) < 2 or entete[0] & 0x0F == 8:
            raise OSError("connexion fermée par le serveur")
        n = entete[1] & 0x7F
        if n == 126:
            n = int.from_bytes(self.s.read(2), "big")
        return json.loads(self.s.read(n))

    def fermer(self):
        self.s.close()
