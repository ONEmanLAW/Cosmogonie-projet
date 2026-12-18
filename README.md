# Cosmogonie

Expérience immersive sur le Big Bang : Intro, Chapitre 1, 2, 3, Conclusion.

## Démarrer en 3 étapes

**1. Récupérer le projet** (une fois)

```bash
git clone https://github.com/ONEmanLAW/Cosmogonie-projet.git
cd Cosmogonie-projet
```

**2. Tout installer** (une fois, ~5 minutes : Python, bibliothèques, modèles IA de 1,8 Go + 480 Mo)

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

- **Lancer / Arrêter** : démarre ou coupe le programme d'un appareil (Rover, Atomes, Micro). Parabole est une page web :
  son bouton s'appelle **« Ouvrir »**.
- Les appareils sont rangés par chapitre. Chaque carte se met à jour toute seule, avec une couleur = un sens :
  🟢 en marche / connecté · 🟠 démarrage, ou cherche l'appareil · 🔴 arrêté sur une erreur (la raison est écrite dessous) ·
  ⚪ arrêté / pas connecté (normal). À côté : ce que fait l'appareil (AVANCE, fermé, étape 1 / 3…).
- **Clique sur « Rover »** : caméra en direct + journal du rover (ses messages et ses erreurs).
- En bas de la page principale : le journal du serveur.
- **Clique sur « Atomes »** (Chapitre 1) : caméra + schéma de la molécule de CO₂ à construire avec les cubes de papier
  (**jaune orangé / bleu au milieu / jaune orangé**, de gauche à droite). Chaque cube bien placé se remplit sur le schéma ; quand
  la molécule tient 1,5 s, un grand **« CO₂ réussi ! »** s'affiche. Retirer tous les cubes = on recommence.
  Pose les cubes sur une **feuille blanche** bien éclairée.
- **« Ouvrir » sur la ligne « Parabole »** (Chapitre 1) : la page du visiteur s'ouvre dans un nouvel onglet (à mettre en
  plein écran, avec un casque). Le visiteur se déplace avec les **4 flèches** et cherche le signal **à l'oreille** : un
  fond sonore continu et doux (sonification NASA de l'amas Westerlund 2 : cordes et cloches) et un grésillement de radio de plus en plus fort, rapide et aigu quand il approche. Repère principal au centre : le **viseur**, un cercle de particules qui tourne doucement ; à la
  1re flèche il se coupe en 2 demi-cercles « (  ) » qui s'écartent en douceur ; leur écart est proportionnel à la distance
  qui reste jusqu'au signal (on s'éloigne : ils s'écartent ; on approche : ils se rapprochent ; capté : ils se rattachent
  et tout passe au vert). 2 arcs pâles marquent l'écart maximum, la limite de la zone. Au milieu, une petite flèche en
  particules montre la direction du déplacement. Sous le viseur, le statut « Fréquence : recherche en cours ». À gauche, une petite jauge de 24 barres dans un cadre (vert →
  jaune orangé → rouge) : les barres sous le niveau atteint restent fixes, les 2 à 5 au-dessus clignotent avec les craquements. Dans le périmètre du signal : 3 bips de télémétrie
  puis un accord « spatial » (son de validation), le grésillement s'efface (la radio est « accordée »), « signal capté », les flèches ne font plus rien.
  Pour l'équipe : **R** = nouvelle partie (nouveau signal caché), **D** = afficher la carte (position, signal, périmètre).
  Le dashboard montre « signal 64 % » ou « signal capté ✓ » tant que la page est ouverte.
- **Clique sur « Micro »** : l'encart **Dialogue** = tout ce qu'on a dit depuis le lancement du serveur, l'ordre
  compris, et ce que le rover a fait (▶ AVANCE 2 s, ⏸ pause, ■ stop...). Lien « télécharger (.txt) » pour le garder.
- **Carte « Micro »** (page principale) : la dernière phrase entendue et l'ordre compris, pour toute l'équipe.
  Le programme du micro y envoie tout, qu'il soit lancé par le bouton Lancer ou depuis un terminal.
- En bas de la page principale : le journal du serveur.

Avant de lancer le rover :
- Allume-le, et vérifie qu'il n'est **pas** connecté à l'appli Sphero.
- Autorise la **caméra** et le **Bluetooth** si l'ordi le demande.
- Mauvaise caméra ? Choisis-la par son nom (FaceTime HD, iPhone...) dans le menu à côté du bouton Lancer.

Avant de lancer Atomes :
- Autorise la **caméra** si l'ordi le demande. Atomes et Rover utilisent la même caméra : un seul des deux à la fois.

Avant de lancer le Micro :
- Autorise le **micro** si l'ordi le demande (sur Mac : à l'app qui a lancé le serveur, Terminal ou Visual Studio Code).
- Depuis le dashboard, il écoute le **micro de l'ordinateur** (pas besoin de l'ESP32) et affiche les ordres compris,
  sans faire bouger le rover.
- La 1re fois, le chargement de Whisper prend quelques secondes : attends « J'écoute ! » dans son journal.

Avant d'ouvrir Parabole :
- Branche un **casque** : tout le jeu se joue à l'oreille.
- Clique une fois dans la page, puis appuie sur une flèche : le navigateur ne joue le son qu'après un geste du visiteur.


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
│   ├── index.html             ← page principale : les appareils par chapitre + journal du serveur (replié)
│   ├── appareil.html          ← page d'un appareil : caméra en direct + son journal
│   ├── notice.html            ← notice pour brancher un ESP32 : Wi-Fi, IP et port de chaque salle
│   ├── pinceau.html, .js      ← tableau du pinceau : point rouge + lettre T qui s'allume, Bravo à la fin
│   ├── donnees.js             ← la liste des appareils (rover, micro, atomes, parabole, disque, stèle, pinceau)
│   ├── script.js              ← ce qui affiche les pages
│   └── style.css              ← les couleurs et la mise en page
│
├── chapitre-1-science/
│   ├── atomes/                ← construire la molécule de CO₂ avec des cubes de couleur
│   │   ├── main.py            ← le programme : caméra → cubes → étapes validées → dashboard
│   │   ├── molecule.py        ← trouver les origamis (couleurs OpenCV) + la molécule attendue et les réglages
│   │   └── test_atomes.py     ← tests, sans caméra
│   └── parabole/              ← trouver un signal à l'oreille avec les flèches (page web, servie par le dashboard)
│       ├── index.html         ← la page du visiteur
│       ├── reglages.js        ← TOUS les réglages : vitesse, taille du périmètre, sons (loin → proche)
│       ├── calcul.js          ← distance → proximité → valeurs du son ; déplacement
│       ├── son.js             ← le son (Web Audio) : fond en boucle + grésillement fabriqué
│       ├── viseur.js          ← le viseur et la flèche en particules ; les 2 demi-cercles s'écartent selon la distance
│       ├── parabole.js        ← clavier, blocage dans le périmètre, carte (D), état envoyé au dashboard
│       └── sons/              ← fonds sonores : sonifications NASA (crédits dans LISEZMOI.txt)
│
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
    ├── micro/                 ← parler au rover : micro → texte → ordre
    │   ├── main.py            ← le programme : écoute, écrit ce qu'on dit (Whisper), trouve l'ordre
    │   ├── esp32.py           ← la connexion USB à l'ESP32 (ou le micro de l'ordi pour tester)
    │   ├── esp32_micro.py     ← le code qui tourne SUR l'ESP32 (MicroPython), envoyé à chaque lancement
    │   ├── dashboard.py       ← ce qui part vers le dashboard : état, phrases entendues, journal
    │   ├── ordres.py          ← comprendre une phrase : « tourne à gauche puis avance un peu »... → ordres
    │   ├── pilote.py          ← fait les ordres un par un, met le rover en pause dès qu'on parle
    │   ├── test_micro.py      ← tests, sans micro ni IA
    │   └── whisper-small/     ← modèle IA Whisper (téléchargé par l'installation)
    │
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

### Les modèles d'IA

Rien à faire à la main : l'installation (étape 2) télécharge ce qui manque. Les gros modèles ne sont pas sur GitHub
(ils sont dans `.gitignore`), chacun doit donc lancer l'installation une fois sur sa machine.

| Modèle | Sert à | Taille | Où | Comment il arrive |
|---|---|---|---|---|
| `hand_landmarker.task` (MediaPipe) | Rover : détecter les mains | 7,5 Mo | `autre/rover/` | Dans le dépôt Git (`git clone`) |
| `whisper-small` (faster-whisper) | Micro : écrire ce qu'on dit, hors ligne | 480 Mo, 4 fichiers | `autre/micro/whisper-small/` | Téléchargé par l'installation |
| `d1-Omni-2B-Q8_0.gguf` | Pas encore utilisé | 1,8 Go | `autre/rover/` | Téléchargé par l'installation |

Atomes et Parabole n'ont pas de modèle : Atomes reconnaît les cubes à leur couleur (OpenCV), Parabole fabrique ses sons
dans le navigateur.

**Un téléchargement a été coupé ?** Relance le script d'installation : il reprend là où il s'était arrêté.
**Le micro dit « Modèle Whisper absent » ?** Même chose. En dernier recours, télécharger à la main les 4 fichiers
`config.json`, `tokenizer.json`, `vocabulary.txt` et `model.bin` depuis
https://huggingface.co/Systran/faster-whisper-small/tree/main et les mettre dans `autre/micro/whisper-small/`.

**Règle :** un dossier par fonctionnalité (`autre/rover/`, plus tard d'autres), qui ne contient que son code.
L'installation et le lancement sont communs à tout le projet, à la racine.

Fichiers cachés à la racine : `.gitignore` et `.gitattributes` (réglages pour git) et `.venv/` (créé par l'installation, contient les bibliothèques Python). Pas besoin d'y toucher.

## Pour les développeurs

**Lancer le rover sans le dashboard** (pour déboguer) : `.venv/bin/python autre/rover/main.py`
(Windows : `.venv\Scripts\python autre\rover\main.py`). Une fenêtre caméra s'ouvre, touche **q** pour quitter.

**Atomes sans le dashboard :** `.venv/bin/python chapitre-1-science/atomes/main.py` (fenêtre caméra, **q** pour quitter).
(Windows : `.venv\Scripts\python chapitre-1-science\atomes\main.py`.) Autre caméra : ajoute son numéro, ex. `chapitre-1-science/atomes/main.py 1`.
Changer la molécule ou les couleurs : `ATTENDU` en haut de `chapitre-1-science/atomes/molecule.py` (couleurs possibles : noir, rouge, fuchsia,
bleu, vert, jaune, orange). Un cube mal reconnu : régler sa ligne dans `COULEURS`, au même endroit (jaune et bleu : mesurés sur nos vrais
origamis). Pour voir ce qui est reconnu : `MONTRER_COULEURS = True` en haut de `chapitre-1-science/atomes/main.py` colorie sur la caméra les
pixels pris pour du jaune ou du bleu.
**Choix de la caméra :** menu à côté du bouton Lancer, avec le nom des caméras branchées (« FaceTime HD » = le Mac,
« iPhone 14 » = l'iPhone en Caméra de Continuité, même compte Apple, mis à jour toutes les 5 s). Gardé par le navigateur.
Changer de caméra pendant que ça tourne relance le programme. Hors Mac : le menu propose les numéros 0, 1, 2. Même caméra que le rover : ne pas lancer les deux en même temps.

**Parabole :** tout se règle dans `chapitre-1-science/parabole/reglages.js`, puis on recharge la page. Le grésillement a 4 réglages, chacun
`[loin, proche]` : `volume`, `craquementsParSeconde`, `aigu` (Hz) et `souffle`. Entre les deux, la valeur suit la proximité
(0 au-delà de `portee`, 1 dans le `rayon`), élevée à la puissance `courbe` (1 = régulier, 2-3 = surtout tout près).
`cible: { x: 120, y: 30 }` fixe le signal au lieu de le tirer au hasard. Tiré au hasard, il est caché assez loin pour
qu'au départ la jauge soit au plus au niveau `niveauMaxDepart` (3 barres), mais toujours à portée du grésillement. Autre fond sonore : `fond.fichier` (4 sonifications NASA
dans `chapitre-1-science/parabole/sons/`, liste et volumes conseillés dans `reglages.js`). Le viseur se règle dans `viseur` (taille, écart, durée, rebond, couleurs). La page passe par le serveur du dashboard (`http://localhost:8000/parabole/`) ; ouverte en double-clic
elle marche aussi, mais n'apparaît pas sur le dashboard.

**Le micro sans le dashboard :** `.venv/bin/python autre/micro/main.py` (ajoute `--micro-du-mac` pour forcer le micro de l'ordi).
(Windows : `.venv\Scripts\python autre\micro\main.py`. Malgré son nom, `--micro-du-mac` marche aussi sur Windows : c'est le micro de l'ordi.)
**Piloter le rover à la voix :** ajoute `--piloter-rover` (rover posé au sol, loin des bords). Ordres : « avance » / « recule » (3 s, ou « un peu », « 5 secondes », « 50 centimètres »,
« doucement », « vite »), « plus vite », « ralentis », « continue », « tourne à gauche / à droite » (45°),
« quart de tour » (90°), « demi-tour » (180°), « encore un peu » (15° de plus), « stop ». Liste complète et réglages
en haut de `autre/micro/ordres.py`. **Plusieurs ordres dans une phrase** : « tourne à gauche, puis avance 2 secondes, et recule
un peu » (séparés par « puis », « et », « ensuite », une virgule...) ; ils sont faits un par un (`autre/micro/pilote.py`).
**Stop plus rapide :** le rover se met en pause dès qu'on commence à parler (`PAUSE_QUAND_ON_PARLE` en haut de
`autre/micro/main.py`) ; si ce n'était pas un ordre, il reprend. Whisper tourne sur la puce graphique du Mac (~0,3 s par phrase),
sinon sur le processeur (~1 s). Chaque mouvement s'arrête tout seul à la fin de sa durée. Le journal et les phrases
s'affichent aussi sur le dashboard s'il est lancé. Ne pas lancer « Rover » (gestes) en même temps : un seul programme par rover.
Tester le branchement du micro sur l'ESP32 (sans l'IA) : `.venv/bin/python autre/micro/esp32.py` affiche le volume, qui doit bouger quand tu parles.
(Windows : `.venv\Scripts\python autre\micro\esp32.py`.)
L'ESP32 doit avoir MicroPython. S'il ne l'a pas : avec l'appli **Thonny**, menu Outils > Options > Interpréteur >
« Install or update MicroPython (esptool) ». ESP32 pas trouvé en USB ? Essaie un autre câble (certains ne font que charger),
et sur Windows installe le pilote de sa puce USB (CP210x ou CH340, écrit sur la carte). Type de micro et broches : en haut de `autre/micro/esp32.py` (`TYPE_MICRO`, `BROCHE_AO`, `GAIN_ESP32`),
schémas de branchement dans `autre/micro/esp32_micro.py`. Micro actuel : la carte rouge analogique, **AO → GPIO 34**.

**Lancer les tests d'une partie** (sans caméra, sans rover, sans micro ; l'installation les lance déjà tous) :

| Partie | 🍎 Mac | 🪟 Windows |
|---|---|---|
| Rover | `.venv/bin/python autre/rover/test_fingers.py` | `.venv\Scripts\python autre\rover\test_fingers.py` |
| Atomes | `.venv/bin/python chapitre-1-science/atomes/test_atomes.py` | `.venv\Scripts\python chapitre-1-science\atomes\test_atomes.py` |
| Micro | `.venv/bin/python autre/micro/test_micro.py` | `.venv\Scripts\python autre\micro\test_micro.py` |

Parabole n'a pas de tests : on ouvre la page et on joue (touche **D** pour voir la carte).

**Enlever la blague des 10 doigts :** supprimer `autre/rover/blague.py`, `autre/rover/sons-blague/` et les 2 lignes marquées `BLAGUE` dans `autre/rover/main.py`.
