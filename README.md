# Cosmogonie

Expérience immersive sur le Big Bang : Intro, Chapitre 1, 2, 3, Conclusion.

## Dossiers

| Dossier | Contenu |
|---|---|
| `dashboard/` | Site pour voir quels appareils sont connectés (aperçu, fausses données pour l'instant) |
| `rover/` | Pilotage du rover Sphero RVR par gestes devant la caméra |

## Installation

### Dashboard

Rien à installer : ouvrir `dashboard/index.html` dans un navigateur.

### Rover

Il faut **Python 3.9 à 3.12** (mediapipe ne marche pas encore partout avec les versions plus récentes).

```bash
cd rover
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Lancer :

```bash
.venv/bin/python main.py      # q pour quitter
.venv/bin/python main.py 1    # si la mauvaise caméra s'ouvre
```

Tester sans caméra ni rover :

```bash
.venv/bin/python test_fingers.py
```

Le rover (`RV-4531`) doit être allumé et **pas** connecté ailleurs (ex. l'appli Sphero).
Sur Mac, autoriser la caméra et le Bluetooth pour le Terminal la première fois.

## Fichiers à télécharger à part

Ces fichiers sont trop gros pour GitHub, ils ne sont pas dans le dépôt :

| Fichier | Où le mettre | Obligatoire ? |
|---|---|---|
| `d1-Omni-2B-Q8_0.gguf` (1,7 Go) | `rover/` | Non, pas encore utilisé par le code. Demander le lien à l'équipe. |

> Si vous ajoutez un gros fichier (modèle, vidéo, son…), ajoutez-le dans ce tableau et dans `.gitignore`.
