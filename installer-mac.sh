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

# 4. Les gros fichiers qui ne sont pas sur GitHub (trop lourds) : on les télécharge
MODELE=autre/rover/d1-Omni-2B-Q8_0.gguf
if [ ! -f "$MODELE" ]; then
  echo "→ Téléchargement du modèle IA d1-Omni-2B (1,8 Go, quelques minutes)..."
  # -C - : si le téléchargement a été coupé, il reprend là où il s'était arrêté
  curl -L --fail -C - --progress-bar -o "$MODELE.part" \
    "https://huggingface.co/LiquidAI/d1-Omni-2B-GGUF/resolve/main/d1-Omni-2B-Q8_0.gguf"
  mv "$MODELE.part" "$MODELE"
fi

# Le modèle Whisper (l'IA qui écrit ce qu'on dit au micro) : 4 fichiers, 480 Mo
WHISPER=autre/micro/whisper-small
mkdir -p "$WHISPER"
for FICHIER in config.json tokenizer.json vocabulary.txt model.bin; do
  if [ ! -f "$WHISPER/$FICHIER" ]; then
    echo "→ Téléchargement du modèle IA Whisper : $FICHIER..."
    curl -L --fail -C - --progress-bar -o "$WHISPER/$FICHIER.part" \
      "https://huggingface.co/Systran/faster-whisper-small/resolve/main/$FICHIER"
    mv "$WHISPER/$FICHIER.part" "$WHISPER/$FICHIER"
  fi
done

# 5. Vérification : on lance les tests de chaque partie
echo "→ Vérification..."
.venv/bin/python autre/rover/test_fingers.py
.venv/bin/python autre/micro/test_micro.py
.venv/bin/python chapitre-1-science/atomes/test_atomes.py
# (ajouter ici les tests des prochaines parties)

echo ""
echo "✅ Tout est installé. Pour lancer : ./lancer-mac.sh"
