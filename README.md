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
│   ├── index.html             ← la page (double-clic pour l'ouvrir)
│   ├── style.css              ← les couleurs et la mise en page
│   ├── script.js              ← ce qui affiche le tableau
│   └── donnees.js             ← la liste des appareils (fausses données pour l'instant)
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

Toujours depuis la racine du projet (`Cosmogonie-projet/`).

**Le rover**

| 🍎 Mac | 🪟 Windows |
|---|---|
| `.venv/bin/python rover/main.py` | `.venv\Scripts\python rover\main.py` |

- Allume le rover avant, et vérifie qu'il n'est **pas** connecté à l'appli Sphero.
- Autorise la **caméra** et le **Bluetooth** si l'ordi le demande.
- Pour quitter : touche **q** dans la fenêtre de la caméra.
- Mauvaise caméra ? Ajoute `1` à la fin : `rover/main.py 1`.

**Le dashboard** : double-clic sur `dashboard/index.html`.

## Ajouter une nouvelle partie au projet

1. Crée un dossier pour elle à la racine (ex. `chapitre-1/`).
2. Si elle a besoin de bibliothèques Python : ajoute-les dans `requirements.txt`.
3. Si elle a des tests : ajoute-les à la fin des **deux** scripts d'installation.
4. Ajoute-la dans l'arbre et dans « Lancer » ci-dessus.

## Bon à savoir

- **`.venv`** : le dossier créé par l'installation, qui contient les bibliothèques Python. Il n'est pas sur GitHub, chacun le crée avec le script.
- **Gros fichiers** (pas sur GitHub, à récupérer à part) : `rover/d1-Omni-2B-Q8_0.gguf` (1,7 Go, modèle IA pas encore utilisé). Si vous ajoutez un gros fichier, notez-le ici et dans `.gitignore`.
