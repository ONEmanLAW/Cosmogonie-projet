# Test des limites d'un capteur de mouvement PIR (HC-SR501)
# ESP32 + MicroPython + Thonny
#
# Cablage : VCC -> VIN (5V)   GND -> GND   OUT -> GPIO 27

from machine import Pin
import time

# ---------- Reglages ----------
PIN_PIR = 27
PIN_LED = 2            # LED bleue integree sur beaucoup d'ESP32
CHAUFFE_S = 60         # stabilisation du capteur a l'allumage
PLACEMENT_S = 10       # temps pour aller te placer
CALME_S = 4            # duree sans detection exigee avant un essai
FENETRE_S = 8          # duree pendant laquelle tu bouges
ESSAIS = 3             # nombre d'essais par test
FICHIER = "resultats_pir.csv"
# ------------------------------

pir = Pin(PIN_PIR, Pin.IN, Pin.PULL_DOWN)
led = Pin(PIN_LED, Pin.OUT, value=0)

MOUVEMENTS = {
    "0": "immobile (temoin)",
    "1": "doigts",
    "2": "main",
    "3": "bras",
    "4": "un pas de cote",
    "5": "marche en travers",
    "6": "marche vers capteur",
}

resultats = []   # (distance, angle, mouvement, detections, essais, delai moyen)


def compte_a_rebours(secondes, message):
    for s in range(secondes, 0, -1):
        print(message, s, "s")
        time.sleep(1)


def attendre_calme(limite_s=60):
    """Attend que la sortie reste a 0 pendant CALME_S secondes."""
    debut = time.ticks_ms()
    dernier_actif = debut
    while time.ticks_diff(time.ticks_ms(), debut) < limite_s * 1000:
        if pir.value():
            dernier_actif = time.ticks_ms()
        elif time.ticks_diff(time.ticks_ms(), dernier_actif) >= CALME_S * 1000:
            return True
        time.sleep_ms(10)
    return False


def un_essai():
    """Renvoie le delai de detection en ms, ou None si rien n'est detecte."""
    led.value(1)                       # LED allumee = BOUGE
    print(">>> BOUGE !")
    debut = time.ticks_ms()
    delai = None
    while time.ticks_diff(time.ticks_ms(), debut) < FENETRE_S * 1000:
        if pir.value():
            delai = time.ticks_diff(time.ticks_ms(), debut)
            break
        time.sleep_ms(10)
    led.value(0)
    if delai is not None:              # clignotement rapide = DETECTE
        for _ in range(6):
            led.value(1)
            time.sleep_ms(80)
            led.value(0)
            time.sleep_ms(80)
    return delai


def lire_nombre(question):
    while True:
        try:
            return float(input(question).strip().replace(",", "."))
        except ValueError:
            print("Entre un nombre, par exemple 2.5")


def sauver(ligne):
    try:
        with open(FICHIER, "a") as f:
            f.write(";".join(str(v) for v in ligne) + "\n")
    except OSError as e:
        print("Sauvegarde impossible :", e)


def faire_test():
    distance = lire_nombre("Distance au capteur en metres : ")
    angle = lire_nombre("Angle en degres (0 = en face) : ")
    for cle in sorted(MOUVEMENTS):
        print(" ", cle, "=", MOUVEMENTS[cle])
    choix = input("Mouvement : ").strip()
    if choix not in MOUVEMENTS:
        print("Choix inconnu, test annule.")
        return
    mouvement = MOUVEMENTS[choix]

    compte_a_rebours(PLACEMENT_S, "Va te placer...")
    delais = []
    faits = 0
    for n in range(1, ESSAIS + 1):
        print("Essai", n, "/", ESSAIS, ": ne bouge plus...")
        if not attendre_calme():
            print("Le capteur ne se calme pas : essai ignore.")
            continue
        faits += 1
        delai = un_essai()
        if delai is None:
            print("    RIEN DETECTE")
        else:
            print("    DETECTE en", delai, "ms")
            delais.append(delai)

    if faits == 0:
        print("Aucun essai valable.")
        return
    moyen = sum(delais) // len(delais) if delais else "-"
    ligne = (distance, angle, mouvement, len(delais), faits, moyen)
    resultats.append(ligne)
    sauver(ligne)
    print("Bilan :", len(delais), "/", faits, "detections")


def afficher_resultats():
    if not resultats:
        print("Aucun resultat pour l'instant.")
        return
    print("\n{:>6} {:>6}  {:<20} {:>6} {:>9}".format(
        "dist", "angle", "mouvement", "score", "delai ms"))
    for d, a, m, ok, total, moyen in sorted(resultats, key=lambda r: (r[2], r[1], r[0])):
        print("{:>6} {:>6}  {:<20} {:>6} {:>9}".format(
            str(d), str(a), m, "{}/{}".format(ok, total), str(moyen)))

    print("\nPortee fiable (tous les essais detectes) :")
    portee = {}
    for d, a, m, ok, total, _ in resultats:
        if ok == total and d > portee.get((m, a), -1):
            portee[(m, a)] = d
    if not portee:
        print("  aucune")
    for (m, a), d in sorted(portee.items()):
        print("  {} a {} deg : {} m".format(m, a, d))


def mode_direct():
    print("Mode direct (Ctrl+C pour revenir au menu)")
    etat = 0
    debut = time.ticks_ms()
    try:
        while True:
            v = pir.value()
            if v != etat:
                etat = v
                led.value(v)
                if v:
                    debut = time.ticks_ms()
                    print("MOUVEMENT")
                else:
                    print("  fin, sortie active", time.ticks_diff(time.ticks_ms(), debut), "ms")
            time.sleep_ms(10)
    except KeyboardInterrupt:
        led.value(0)


def main():
    if input("Capteur deja chaud ? (o/n) : ").strip().lower() != "o":
        compte_a_rebours(CHAUFFE_S, "Stabilisation...")
    while True:
        print("\n1 = Mode direct   2 = Faire un test   3 = Resultats   4 = Quitter")
        choix = input("Choix : ").strip()
        if choix == "1":
            mode_direct()
        elif choix == "2":
            faire_test()
        elif choix == "3":
            afficher_resultats()
        elif choix == "4":
            break


main()
