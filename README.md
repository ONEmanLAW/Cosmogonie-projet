# Cosmogonie

Expérience immersive sur le Big Bang : Intro, Chapitre 1, 2, 3, Conclusion.

## Le projet

```
Cosmogonie-projet/
├── README.md                  ← ce fichier
├── installer-mac.sh           ← installe tout le projet (Mac)
├── installer-windows.bat      ← installe tout le projet (Windows)
├── requirements.txt           ← toutes les bibliothèques Python du projet
│
├── dashboard/                 ← le site pour voir quels appareils sont connectés
│   ├── index.html             ← la page principale : un tableau par chapitre + journal du serveur
│   ├── appareil.html          ← la page d'un appareil : caméra en direct + son journal
│   ├── style.css              ← les couleurs et la mise en page
│   ├── script.js              ← ce qui affiche le tableau
│   ├── donnees.js             ← la liste des appareils (pour l'instant : le rover)
│   └── serveur.py             ← reçoit l'état des appareils et l'affiche en direct
│
└── rover/                     ← pilotage du rover par gestes devant la caméra
    ├── main.py                ← le programme à lancer : caméra → gestes → rover
    ├── rover.py               ← la connexion Bluetooth au rover
    ├── test_fingers.py        ← tests, sans caméra ni rover
    └── hand_landmarker.task   ← le modèle IA qui détecte les mains
```

**Règle :** un dossier par fonctionnalité (`rover/`, plus tard d'autres), qui ne contient que son code.
L'installation est commune à tout le projet, à la racine.

Deux fichiers cachés à la racine, `.gitignore` et `.gitattributes`, sont des réglages pour git. Pas besoin d'y toucher.

## Installer (une seule fois)

```bash
git clone https://github.com/ONEmanLAW/Cosmogonie-projet.git
cd Cosmogonie-projet
```

| 🍎 Mac | 🪟 Windows |
|---|---|
| `./installer-mac.sh` | `.\installer-windows.bat` (ou double-clic dessus) |

À la fin, tu dois voir **Tout est installé**.

## Lancer

**1. Lance le serveur** (dans un terminal, à la racine du projet `Cosmogonie-projet/`) :

| 🍎 Mac | 🪟 Windows |
|---|---|
| `.venv/bin/python dashboard/serveur.py` | `.venv\Scripts\python dashboard\serveur.py` |

**2. Ouvre http://localhost:8000** dans ton navigateur.

**3. Tout le reste se fait sur le dashboard** : bouton **Lancer** sur la ligne du rover.
La ligne se met à jour toute seule :
- 🔴 **programme pas lancé**
- 🟡 **démarrage du programme…** puis **programme lancé, appareil pas encore connecté** : il cherche le rover en Bluetooth
- 🟢 **en ligne · AVANCE** (ou TOURNE, VOLANT…) : tout marche

Bouton **Arrêter** pour couper.

**Clique sur « Rover »** pour ouvrir sa page : la **caméra en direct** et son **journal** (ce qu'affiche le programme, et ses erreurs).
Le **journal du serveur** est en bas de la page principale. Tout s'affiche aussi dans le terminal du serveur.
Pour tout couper : **Ctrl+C** dans le terminal du serveur.

Avant de lancer le rover :
- Allume-le, et vérifie qu'il n'est **pas** connecté à l'appli Sphero.
- Autorise la **caméra** et le **Bluetooth** si l'ordi le demande.
- Mauvaise caméra ? Change le numéro de caméra (`"0"`) dans `PROGRAMMES`, en haut de `dashboard/serveur.py`.

**Sans le dashboard** (pour déboguer) : `.venv/bin/python rover/main.py` (Windows : `.venv\Scripts\python rover\main.py`), touche **q** pour quitter.

## Ajouter une nouvelle partie au projet

1. Crée un dossier pour elle à la racine (ex. `chapitre-1/`).
2. Si elle a besoin de bibliothèques Python : ajoute-les dans `requirements.txt`.
3. Si elle a des tests : ajoute-les à la fin des **deux** scripts d'installation.
4. Ajoute-la dans l'arbre et dans « Lancer » ci-dessus.

## Bon à savoir

- **`.venv`** : le dossier créé par l'installation, qui contient les bibliothèques Python. Il n'est pas sur GitHub, chacun le crée avec le script.
- **Gros fichiers** (pas sur GitHub, à récupérer à part) : `rover/d1-Omni-2B-Q8_0.gguf` (1,7 Go, modèle IA pas encore utilisé). Si vous ajoutez un gros fichier, notez-le ici et dans `.gitignore`.
