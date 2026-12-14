#!/bin/sh
# Installe tout ce qu'il faut pour le projet (Mac).
# À la racine du projet :  ./installer-mac.sh
# On peut le relancer sans risque, il ne refait que ce qui manque.

set -e  # s'arrête à la première erreur
cd "$(dirname "$0")"

# 1. Homebrew (le gestionnaire d'installation du Mac)
if ! command -v brew >/dev/null 2>&1; then
  echo "❌ Homebrew n'est pas installé."
  echo "   Installe-le avec la commande indiquée sur https://brew.sh puis relance ./installer-mac.sh"
  exit 1
fi

# 2. Python 3.11
if ! command -v python3.11 >/dev/null 2>&1; then
  echo "→ Installation de Python 3.11..."
  brew install python@3.11
fi

# 3. L'environnement Python du projet (dossier .venv) et les bibliothèques de requirements.txt
echo "→ Création de l'environnement Python dans .venv..."
python3.11 -m venv .venv
echo "→ Installation des bibliothèques (1 à 2 minutes)..."
.venv/bin/pip install --quiet --upgrade pip
.venv/bin/pip install --quiet -r requirements.txt

# 4. Vérification : on lance les tests de chaque partie
echo "→ Vérification..."
.venv/bin/python rover/test_fingers.py
# (ajouter ici les tests des prochaines parties)

echo ""
echo "✅ Tout est installé."
