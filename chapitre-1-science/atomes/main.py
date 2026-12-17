"""Chapitre 1 · Atomes : construire la molécule de CO₂ avec des cubes de papier devant la caméra.
Les cubes sont lus de gauche à droite ; le dashboard montre les étapes validées et « réussi » à la fin.
La molécule attendue et les réglages de couleurs : en haut de chapitre-1-science/atomes/molecule.py.
Conseil : poser les cubes sur une feuille blanche, bien éclairée.

Lancer depuis la racine du projet : .venv/bin/python chapitre-1-science/atomes/main.py [numéro_caméra]   (q pour quitter)
Numéro de caméra : sur le dashboard, le menu à côté de Lancer les affiche par leur nom (iPhone, FaceTime HD...).
Avec --sans-fenetre (c'est ce que fait le dashboard) : pas de fenêtre caméra, l'image se voit sur le dashboard.
"""
import json, sys, threading, time, urllib.request
import cv2
from molecule import ATTENDU, COULEURS, MOLECULE, Validation, masques_couleurs, reduire, trouver_cubes

MIROIR = True  # comme un miroir : ce qui est à ta gauche est à gauche de l'image
# Réglage des couleurs : les pixels reconnus comme jaune, bleu... sont coloriés sur l'image de la caméra.
# Pratique pour régler COULEURS (chapitre-1-science/atomes/molecule.py) ; mettre False pour l'image normale.
MONTRER_COULEURS = True
LARGEUR_IMAGE = 960  # l'image de la caméra est réduite à cette largeur (plus fluide sur le dashboard)

DASHBOARD = "http://127.0.0.1:8000"
NOM_DASHBOARD = "Atomes"  # doit être le même nom que dans dashboard/donnees.js

derniere_image = None  # la dernière image filmée (avec les dessins), envoyée au dashboard


def envoyer(chemin, donnees, type_contenu):
    """Envoie des données au dashboard. S'il n'est pas lancé, on ignore : le programme marche quand même."""
    requete = urllib.request.Request(DASHBOARD + chemin, data=donnees, headers={"Content-Type": type_contenu})
    try:
        urllib.request.urlopen(requete, timeout=0.5)
    except OSError:
        pass


def etat_pour_le_dashboard(validation):
    total = len(ATTENDU)
    return {
        "nom": NOM_DASHBOARD,
        "connecte": True,  # la caméra marche
        "mouvement": f"{MOLECULE} réussi ✓" if validation.reussi else f"étape {validation.etapes} / {total}",
        # Pour le schéma de la page Atomes :
        "molecule": MOLECULE,
        "attendu": [{"couleur": c, "atome": a, "affichage": COULEURS[c]["affichage"]} for c, a in ATTENDU],
        "etapes": total if validation.reussi else validation.etapes,
        "reussi": validation.reussi,
        "message": validation.message,
    }


def prevenir_dashboard(validation):
    """2 fois par seconde : l'état (étapes validées, réussi...) part au dashboard."""
    while True:
        envoyer("/etat", json.dumps(etat_pour_le_dashboard(validation)).encode(), "application/json")
        time.sleep(0.5)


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


def ouvrir_camera(index):
    print(f"Ouverture de la caméra n°{index}...", flush=True)
    cam = cv2.VideoCapture(index)
    for essai in range(15):  # la 1re fois, macOS demande l'autorisation : on attend la réponse
        if cam.isOpened():
            return cam
        if essai == 0:
            print("Caméra pas disponible : si macOS demande l'autorisation, clique sur Autoriser "
                  f"(sinon, la caméra n°{index} n'existe peut-être pas). Nouvel essai pendant 15 s...", flush=True)
        time.sleep(1)
        cam = cv2.VideoCapture(index)
    sys.exit(f"Caméra n°{index} introuvable ou refusée. Choisis une autre caméra à côté du bouton Lancer. "
             "Si aucune ne marche : Réglages Système > Confidentialité et sécurité > Caméra > autorise "
             "l'app qui a lancé le serveur (Terminal ou Visual Studio Code), puis relance le serveur.")


def couleur_bgr(couleur):
    """« #f06ab4 » (couleur d'affichage) -> (b, v, r) pour OpenCV. Le noir est dessiné en cyan pour se voir."""
    if couleur == "noir":
        return (255, 255, 0)
    hexa = COULEURS[couleur]["affichage"].lstrip("#")
    r, v, b = (int(hexa[i:i + 2], 16) for i in (0, 2, 4))
    return (b, v, r)


def colorier_les_couleurs_reconnues(image):
    """Mode réglage : chaque pixel reconnu prend (à moitié) la couleur d'affichage de sa couleur."""
    petite, _ = reduire(image)
    coloriee = image.copy()
    for couleur, masque in masques_couleurs(petite).items():
        masque = cv2.resize(masque.astype("uint8"), (image.shape[1], image.shape[0]), interpolation=cv2.INTER_NEAREST)
        coloriee[masque > 0] = couleur_bgr(couleur)
    cv2.addWeighted(coloriee, 0.6, image, 0.4, 0, dst=image)


def dessiner(image, cubes, validation):
    if MONTRER_COULEURS:
        colorier_les_couleurs_reconnues(image)
    for n, cube in enumerate(cubes, 1):
        x, y, l, h = cube["x"], cube["y"], cube["l"], cube["h"]
        trait = couleur_bgr(cube["couleur"])
        cv2.rectangle(image, (x, y), (x + l, y + h), (0, 0, 0), 6)
        cv2.rectangle(image, (x, y), (x + l, y + h), trait, 3)
        cv2.putText(image, f"{n}. {cube['couleur']}", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 5)
        cv2.putText(image, f"{n}. {cube['couleur']}", (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.8, trait, 2)
    if validation.reussi:
        texte, couleur = f"{MOLECULE.replace('₂', '2')} REUSSI !", (0, 200, 0)
    else:
        texte, couleur = f"etape {validation.etapes} / {len(ATTENDU)}", (255, 255, 255)
    cv2.putText(image, texte, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.3, (0, 0, 0), 6)
    cv2.putText(image, texte, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.3, couleur, 3)


def main():
    global derniere_image
    fenetre = "--sans-fenetre" not in sys.argv
    arguments = [a for a in sys.argv[1:] if a != "--sans-fenetre"]
    cam = ouvrir_camera(int(arguments[0]) if arguments else 0)
    validation = Validation()
    threading.Thread(target=prevenir_dashboard, args=(validation,), daemon=True).start()
    threading.Thread(target=envoyer_images, daemon=True).start()
    print(f"Prêt : construis la molécule de {MOLECULE} ({' / '.join(c for c, _ in ATTENDU)}, de gauche à droite).",
          flush=True)

    etapes, reussi, rates = None, False, 0
    while True:
        ok, image = cam.read()
        if not ok:  # la caméra met parfois quelques secondes à envoyer sa 1re image
            rates += 1
            if rates > 100:
                sys.exit("La caméra n'envoie pas d'image : choisis une autre caméra à côté du bouton Lancer.")
            time.sleep(0.05)
            continue
        rates = 0
        if MIROIR:
            image = cv2.flip(image, 1)
        if image.shape[1] > LARGEUR_IMAGE:
            image = cv2.resize(image, (LARGEUR_IMAGE, round(image.shape[0] * LARGEUR_IMAGE / image.shape[1])),
                               interpolation=cv2.INTER_AREA)
        cubes = trouver_cubes(image)
        validation.ajouter([c["couleur"] for c in cubes])

        # Dans le journal : seulement les changements (une fois réussi, les étapes ne comptent plus)
        if (None if validation.reussi else validation.etapes, validation.reussi) != (etapes, reussi):
            etapes, reussi = None if validation.reussi else validation.etapes, validation.reussi
            print(f"✅ RÉUSSI : molécule de {MOLECULE} validée !" if reussi
                  else f"étape {etapes} / {len(ATTENDU)} · {validation.message}", flush=True)

        dessiner(image, cubes, validation)
        derniere_image = image
        if fenetre:
            cv2.imshow("Atomes", image)
            if cv2.waitKey(1) & 0xFF == ord("q"):
                break
    cam.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
