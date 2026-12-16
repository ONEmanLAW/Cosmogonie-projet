# Cosmogonie

Expérience immersive sur le Big Bang : Intro, Chapitre 1, 2, 3, Conclusion.

## Démarrer en 3 étapes

**1. Récupérer le projet** (une fois)

```bash
git clone https://github.com/ONEmanLAW/Cosmogonie-projet.git
cd Cosmogonie-projet
```

**2. Tout installer** (une fois, ~5 minutes : Python, bibliothèques, modèle IA de 1,8 Go)

| 🍎 Mac | 🪟 Windows |
|---|---|
| `./installer-mac.sh` | `.\installer-windows.bat` (ou double-clic dessus) |

**3. Lancer** (à chaque fois)

| 🍎 Mac | 🪟 Windows |
|---|---|
| `./lancer-mac.sh` | `.\lancer-windows.bat` (ou double-clic dessus) |

Le dashboard s'ouvre dans le navigateur (http://localhost:8000). Tout le reste se fait dessus.
Pour arrêter : **Ctrl+C** dans le terminal (ou fermer la fenêtre).

---

## Utiliser le dashboard

- **Lancer / Arrêter** : démarre ou coupe le programme du rover.
- La ligne du rover se met à jour toute seule :
  🔴 programme pas lancé · 🟡 démarrage / recherche du rover en Bluetooth · 🟢 en ligne · AVANCE (ou TOURNE, VOLANT…)
- **Clique sur « Rover »** : caméra en direct + journal du rover (ses messages et ses erreurs).
- En bas de la page principale : le journal du serveur.

Avant de lancer le rover :
- Allume-le, et vérifie qu'il n'est **pas** connecté à l'appli Sphero.
- Autorise la **caméra** et le **Bluetooth** si l'ordi le demande.
- Mauvaise caméra ? Change le numéro (`"0"` → `"1"`) dans `PROGRAMMES`, en haut de `dashboard/serveur.py`.

## Le projet

```
Cosmogonie-projet/
├── README.md                  ← ce fichier
├── installer-mac.sh           ← 2. installe tout (Mac)
├── installer-windows.bat      ← 2. installe tout (Windows)
├── lancer-mac.sh              ← 3. lance le dashboard (Mac)
├── lancer-windows.bat         ← 3. lance le dashboard (Windows)
├── requirements.txt           ← les bibliothèques Python du projet
│
├── dashboard/                 ← le site pour voir et piloter les appareils
│   ├── serveur.py             ← le serveur : lance les programmes, reçoit leur état
│   ├── index.html             ← page principale : un tableau par chapitre + journal du serveur
│   ├── appareil.html          ← page d'un appareil : caméra en direct + son journal
│   ├── notice.html            ← notice pour brancher un ESP32 : Wi-Fi, IP et port de chaque salle
│   ├── pinceau.html, .js      ← tableau du pinceau : point rouge + lettre T qui s'allume, Bravo à la fin
│   ├── donnees.js             ← la liste des appareils (rover, disque, stèle, pinceau)
│   ├── script.js              ← ce qui affiche les pages
│   └── style.css              ← les couleurs et la mise en page
│
├── chapitre-1-science/        ← le code des appareils du chapitre 1 (vide pour l'instant)
├── chapitre-2-mythologie/     ← le code des appareils du chapitre 2 (vide pour l'instant)
│
├── chapitre-3-philosophie/
│   ├── disque/                ← ESP32 n°1 (MicroPython, via Thonny) : bouton fermé/ouvert → serveur
│   │   ├── boot.py            ← connecte le Wi-Fi au démarrage (nom + mot de passe ici)
│   │   ├── ws.py              ← la connexion WebSocket au serveur (IP du serveur ici)
│   │   └── main.py            ← le bouton
│   ├── stele/                 ← ESP32 n°2 : badge RFID validé seulement si le disque est fermé
│   │   ├── boot.py, ws.py     ← les mêmes que dans disque/ (si tu changes le Wi-Fi ou l'IP : change les deux)
│   │   ├── main.py            ← la validation (le serveur lui transmet l'état du disque)
│   │   ├── lire_uid.py        ← affiche l'UID d'un badge, pour le mettre dans main.py
│   │   └── mfrc522.py         ← le pilote du lecteur RFID RC522
│   └── pinceau/               ← ESP32 n°3 : gyroscope MPU-6050, le pinceau devient un pointeur (x, y) → serveur
│       ├── boot.py, ws.py     ← les mêmes que dans disque/
│       ├── main.py            ← lit le gyroscope, calcule la position du point, l'envoie 20 fois par seconde
│       └── test_axes.py       ← dit quel axe bouge quand on tourne le pinceau, pour régler main.py
│
└── autre/                     ← ce qui n'appartient à aucun chapitre
    └── rover/                 ← pilotage du rover par gestes devant la caméra
        ├── main.py            ← le programme : caméra → gestes → rover
        ├── rover.py           ← la connexion Bluetooth au rover
        ├── test_fingers.py    ← tests, sans caméra ni rover
        ├── hand_landmarker.task ← modèle IA qui détecte les mains
        ├── d1-Omni-2B-Q8_0.gguf ← modèle IA (téléchargé par l'installation, pas encore utilisé)
        ├── blague.py          ← BLAGUE temporaire : 10 doigts → le Mac parle
        └── sons-blague/       ← les sons de la blague
```

**Règle :** un dossier par chapitre (`chapitre-1-science/`, `chapitre-2-mythologie/`, `chapitre-3-philosophie/`, et `autre/` pour le reste),
et dedans un dossier par appareil, qui ne contient que son code. Le `dashboard/` reste à la racine.
L'installation et le lancement sont communs à tout le projet, à la racine.

Fichiers cachés à la racine : `.gitignore` et `.gitattributes` (réglages pour git) et `.venv/` (créé par l'installation, contient les bibliothèques Python). Pas besoin d'y toucher.

## Pour les développeurs

**Lancer le rover sans le dashboard** (pour déboguer) : `.venv/bin/python autre/rover/main.py`
(Windows : `.venv\Scripts\python autre\rover\main.py`). Une fenêtre caméra s'ouvre, touche **q** pour quitter.

**Ajouter une nouvelle partie au projet :**
1. Crée un dossier pour elle dans son chapitre (ex. `chapitre-1-science/lampe/`).
2. Si elle a besoin de bibliothèques Python : ajoute-les dans `requirements.txt`.
3. Si elle a des tests : ajoute-les à la fin des **deux** scripts d'installation.
4. Pour la lancer depuis le dashboard : ajoute-la dans `PROGRAMMES` (`dashboard/serveur.py`) et dans `dashboard/donnees.js`.

**Gros fichiers** (plus de 100 Mo, refusés par GitHub) : ne pas les commiter. Ajoute-les dans `.gitignore`
et fais-les télécharger par les **deux** scripts d'installation (voir le modèle `d1-Omni-2B` comme exemple).

**Enlever la blague des 10 doigts :** supprimer `autre/rover/blague.py`, `autre/rover/sons-blague/` et les 2 lignes marquées `BLAGUE` dans `autre/rover/main.py`.
