# ESP32 du pinceau : le pinceau est un « pointeur laser ».
# Le gyroscope (MPU-6050) mesure de combien on tourne le poignet ; on en fait une position x, y
# (0, 0 = centre du tableau) envoyée au serveur 50 fois par seconde.
# Avec boot.py (connecte le Wi-Fi) et ws.py de ce dossier, sur la même carte.
#
# Branchements MPU-6050 -> ESP32 : VCC -> 3V3, GND -> GND, SCL -> G22, SDA -> G21 (XDA, XCL, AD0, INT : rien)
# Bouton (facultatif) entre G14 et GND : appuyer = le point revient au centre.
from machine import Pin, I2C
import socket, struct, time
from ws import Connexion

# ----- Réglages à ajuster en testant avec le vrai pinceau (lance test_axes.py pour les trouver) -----
# Réglés d'après test_axes.py sur le vrai pinceau (droite = axe Y en « - », lever la pointe = axe X en « + »).
AXE_GAUCHE_DROITE = 1  # quel axe du gyroscope fait bouger le point à gauche/droite (0 = X, 1 = Y, 2 = Z)
AXE_HAUT_BAS = 0       # quel axe fait monter/descendre le point
SENS_X = -1            # mets -1 si le point part à gauche quand tu tournes à droite
SENS_Y = -1            # mets -1 si le point descend quand tu lèves le pinceau
PIXELS_PAR_DEGRE = 15  # plus grand = le point bouge plus vite (moins de bras, plus de poignet)
LARGEUR, HAUTEUR = 800, 600  # taille du tableau : le point ne sort pas du cadre
ZONE_MORTE = 0.5       # en °/s : en dessous, on considère que le pinceau ne bouge pas (limite la dérive)

# ----- Capteur -----
i2c = I2C(0, scl=Pin(22), sda=Pin(21), freq=400000)
trouves = [a for a in i2c.scan() if a in (0x68, 0x69)]
if not trouves:
    raise OSError("MPU-6050 introuvable : vérifie SCL -> G22, SDA -> G21, VCC -> 3V3, GND -> GND")
ADRESSE = trouves[0]
i2c.writeto_mem(ADRESSE, 0x6B, b"\x00")  # réveille le capteur (il démarre en veille)
time.sleep_ms(50)
i2c.writeto_mem(ADRESSE, 0x1A, b"\x03")  # filtre anti-tremblements
i2c.writeto_mem(ADRESSE, 0x1B, b"\x00")  # gyroscope : ±250 °/s, soit 131 unités par °/s


def lire_gyro():
    """Vitesse de rotation sur les 3 axes, en unités brutes."""
    return struct.unpack(">hhh", i2c.readfrom_mem(ADRESSE, 0x43, 6))


def calibrer():
    """Le gyroscope n'affiche jamais exactement 0 à l'arrêt : on mesure ce décalage (pinceau immobile)."""
    print("Calibration : ne bouge pas le pinceau pendant 2 secondes...")
    somme = [0, 0, 0]
    for _ in range(200):
        for i, v in enumerate(lire_gyro()):
            somme[i] += v
        time.sleep_ms(10)
    print("Calibration OK")
    return [s / 200 for s in somme]


decalage = calibrer()  # au démarrage ; ensuite, à chaque clic sur « Recalibrer » dans le dashboard

bouton = Pin(14, Pin.IN, Pin.PULL_UP)
LIMITE_X = LARGEUR / 2 / PIXELS_PAR_DEGRE  # en degrés : au-delà, le point resterait collé au bord
LIMITE_Y = HAUTEUR / 2 / PIXELS_PAR_DEGRE
angle_x = angle_y = 0.0
connexion = None
dernier_envoi = 0
dernier_affichage = 0
affiche = None
avant = time.ticks_us()

while True:
    if connexion is None:
        try:
            connexion = Connexion("Pinceau")
            try:  # chaque position part tout de suite, sans attendre d'en grouper plusieurs (sinon : à-coups)
                connexion.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            except (AttributeError, OSError):
                pass
            print("Connecté au serveur")
        except OSError as e:
            print("Serveur injoignable :", e, "- nouvel essai dans 3 s")
            time.sleep(3)
            avant = time.ticks_us()  # on ne compte pas les 3 s d'attente comme un mouvement
            continue

    # De combien le pinceau a tourné depuis le dernier tour de boucle
    maintenant = time.ticks_us()
    secondes = time.ticks_diff(maintenant, avant) / 1_000_000
    avant = maintenant
    gyro = lire_gyro()
    vitesse_x = (gyro[AXE_GAUCHE_DROITE] - decalage[AXE_GAUCHE_DROITE]) / 131
    vitesse_y = (gyro[AXE_HAUT_BAS] - decalage[AXE_HAUT_BAS]) / 131
    if abs(vitesse_x) > ZONE_MORTE:
        angle_x = max(-LIMITE_X, min(LIMITE_X, angle_x + SENS_X * vitesse_x * secondes))
    if abs(vitesse_y) > ZONE_MORTE:
        angle_y = max(-LIMITE_Y, min(LIMITE_Y, angle_y + SENS_Y * vitesse_y * secondes))
    if bouton.value() == 0:  # bouton appuyé : retour au centre
        angle_x = angle_y = 0.0

    # Toutes les 20 ms (50 fois par seconde) : on lit les ordres du dashboard, puis on envoie la position
    if time.ticks_diff(time.ticks_ms(), dernier_envoi) >= 20:
        try:
            message = connexion.recevoir()
            while message:  # les messages des autres appareils sont ignorés, seul l'ordre « calibrer » compte
                if message.get("ordre") == "calibrer":
                    decalage = calibrer()
                    angle_x = angle_y = 0.0  # le point revient au centre
                    avant = time.ticks_us()  # les 2 s de calibration ne comptent pas comme un mouvement
                message = connexion.recevoir()

            x = round(angle_x * PIXELS_PAR_DEGRE)
            y = round(angle_y * PIXELS_PAR_DEGRE)
            # dans la console Thonny : seulement quand le point bouge, 5 fois par seconde max
            if (x, y) != affiche and time.ticks_diff(time.ticks_ms(), dernier_affichage) >= 200:
                print("point : x =", x, " y =", y)
                affiche = (x, y)
                dernier_affichage = time.ticks_ms()
            connexion.envoyer({"connecte": True, "x": x, "y": y, "mouvement": "x %d · y %d" % (x, y)})
        except (OSError, ValueError) as e:
            print("Connexion perdue :", e)
            connexion.fermer()
            connexion = None
        dernier_envoi = time.ticks_ms()
    time.sleep_ms(5)
