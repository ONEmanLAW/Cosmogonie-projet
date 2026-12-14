#!/bin/sh
# Lance le dashboard et l'ouvre dans le navigateur (Mac).
# À la racine du projet :  ./lancer-mac.sh      Pour arrêter : Ctrl+C
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
  echo "❌ Pas encore installé : lance d'abord ./installer-mac.sh"
  exit 1
fi

(sleep 1 && open http://localhost:8000) &   # ouvre la page une seconde après le démarrage
.venv/bin/python dashboard/serveur.py
