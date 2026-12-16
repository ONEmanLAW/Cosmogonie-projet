"""Caméra -> pilotage du rover.
2 mains = volant (avance, incline pour tourner). 1 main : 5 doigts = tourne, 2 = avance, 1 = recule. Sinon STOP.
Lancer depuis la racine du projet : .venv/bin/python autre/rover/main.py [numéro_caméra]   (q pour quitter)
Avec --sans-fenetre (c'est ce que fait le dashboard) : pas de fenêtre caméra, l'image se voit sur le dashboard.
"""
import os, sys, time, math, json, threading, urllib.request
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions, vision
import blague  # BLAGUE : à enlever (voir autre/rover/blague.py)

GESTES = {5: "TOURNE", 2: "AVANCE", 1: "RECULE"}  # nombre de doigts -> mouvement (le reste = STOP)
VOLANT_SPEED, VOLANT_MAX_DEG, DEAD_DEG = 120, 45, 8  # vitesse, inclinaison pour virage max, zone morte
TIPS, PIPS = [8, 12, 16, 20], [6, 10, 14, 18]  # bouts des doigts / articulation du milieu


def count_fingers(lm):
    """lm = 21 points (x, y). Un doigt est levé si son bout est plus loin du poignet que son articulation."""
    d = lambda a, b: math.dist((lm[a][0], lm[a][1]), (lm[b][0], lm[b][1]))
    n = sum(d(t, 0) > d(p, 0) for t, p in zip(TIPS, PIPS))
    n += d(4, 17) > d(3, 17)  # pouce : bout plus loin de la base de l'auriculaire que son articulation
    return n


def steer(left, right):
    """left/right = centre de chaque main (x, y) dans l'image. Renvoie (angle en degrés, ordre moteurs).
    Main droite plus basse que la gauche = angle positif = virage à droite."""
    angle = math.degrees(math.atan2(right[1] - left[1], right[0] - left[0]))
    s = 0 if abs(angle) < DEAD_DEG else max(-1.0, min(1.0, angle / VOLANT_MAX_DEG))
    l, r = round(VOLANT_SPEED * (1 + s)), round(VOLANT_SPEED * (1 - s))
    return angle, (1, min(l, 255), 1, min(r, 255))


DASHBOARD = "http://127.0.0.1:8000"
NOM_DASHBOARD = "Rover"  # doit être le même nom que dans dashboard/donnees.js
derniere_image = None    # la dernière image filmée (avec les dessins), envoyée au dashboard


def envoyer(chemin, donnees, type_contenu):
    """Envoie des données au dashboard. S'il n'est pas lancé, on ignore : le rover marche quand même."""
    requete = urllib.request.Request(DASHBOARD + chemin, data=donnees, headers={"Content-Type": type_contenu})
    try:
        urllib.request.urlopen(requete, timeout=0.5)
    except OSError:
        pass


def prevenir_dashboard(rover):
    """Toutes les secondes, envoie l'état du rover au dashboard."""
    while True:
        mouvement = "VOLANT" if isinstance(rover.move, tuple) else rover.move  # tuple = ordre moteurs du volant
        etat = {"nom": NOM_DASHBOARD, "connecte": rover.connected, "mouvement": mouvement}
        envoyer("/etat", json.dumps(etat).encode(), "application/json")
        time.sleep(1)


def envoyer_images():
    """Environ 10 fois par seconde, envoie la dernière image de la caméra au dashboard."""
    deja_envoyee = None
    while True:
        image = derniere_image
        if image is not None and image is not deja_envoyee:
            _, jpeg = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 70])
            envoyer("/image?nom=" + NOM_DASHBOARD, jpeg.tobytes(), "image/jpeg")
            deja_envoyee = image
        time.sleep(0.1)


def main():
    global derniere_image
    from rover import Rover  # importé ici pour que test_fingers.py n'ait pas besoin du Bluetooth
    rover = Rover()
    threading.Thread(target=prevenir_dashboard, args=(rover,), daemon=True).start()
    threading.Thread(target=envoyer_images, daemon=True).start()
    fenetre = "--sans-fenetre" not in sys.argv
    arguments = [a for a in sys.argv[1:] if a != "--sans-fenetre"]
    index = int(arguments[0]) if arguments else 0
    cam = cv2.VideoCapture(index)
    for _ in range(15):  # la 1re fois, macOS demande l'autorisation : on attend la réponse
        if cam.isOpened():
            break
        print("En attente de l'autorisation caméra (clique sur Autoriser)...", flush=True)
        time.sleep(1)
        cam = cv2.VideoCapture(index)
    if not cam.isOpened():
        sys.exit("Caméra introuvable : essaie un autre numéro (python autre/rover/main.py 1) et autorise la caméra pour le Terminal.")
    detector = vision.HandLandmarker.create_from_options(vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=os.path.join(os.path.dirname(__file__), "hand_landmarker.task")),
        running_mode=vision.RunningMode.VIDEO, num_hands=2))
    t0, move, misses = time.time(), None, 0
    while True:
        ok, frame = cam.read()
        if not ok:  # la caméra met parfois quelques secondes à envoyer sa 1re image
            misses += 1
            if misses > 100:
                sys.exit("La caméra n'envoie pas d'image : essaie un autre numéro (python autre/rover/main.py 1).")
            time.sleep(0.05)
            continue
        misses = 0
        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        res = detector.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), int((time.time() - t0) * 1000))
        h, w = frame.shape[:2]
        hands = [[(p.x, p.y) for p in hand] for hand in res.hand_landmarks]
        blague.parler_si_dix_doigts(sum(count_fingers(lm) for lm in hands))  # BLAGUE : à enlever
        for lm in hands:
            for x, y in lm:
                cv2.circle(frame, (int(x * w), int(y * h)), 4, (0, 255, 255), -1)
        if len(hands) == 2:  # mode volant : centre de chaque main = base du majeur (point 9)
            left, right = sorted((lm[9] for lm in hands), key=lambda c: c[0])
            angle, order = steer(left, right)
            now, label = "VOLANT", f"VOLANT  {angle:+.0f} deg"
            cv2.line(frame, (int(left[0] * w), int(left[1] * h)), (int(right[0] * w), int(right[1] * h)), (0, 200, 0), 6)
        else:
            fingers = count_fingers(hands[0]) if hands else 0
            now = order = GESTES.get(fingers, "STOP")
            label = f"{now}  ({fingers} doigts)"
        if now != move:
            move = now
            print(move, flush=True)
        rover.move = order
        cv2.putText(frame, "rover connecte" if rover.connected else "rover : connexion...", (20, 95),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        cv2.putText(frame, label, (20, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 0, 255) if move == "STOP" else (0, 200, 0), 3)
        derniere_image = frame
        if fenetre:
            cv2.imshow("testCamerea", frame)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    rover.move = "STOP"
    time.sleep(0.3)  # laisse partir l'ordre « stop » avant de quitter
    cam.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
