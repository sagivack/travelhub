#!/usr/bin/env bash
# Exécuté par Render à chaque déploiement (voir render.yaml à la racine du dépôt).
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --noinput
python manage.py migrate --noinput
# Crée les comptes et voyages de démonstration seulement s'ils n'existent pas encore.
python manage.py seed_demo --si-absent
