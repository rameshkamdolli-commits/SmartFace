#!/usr/bin/env bash
# Build script for Linux cloud deployment (Render / Railway)
set -o errexit

pip install --upgrade pip
pip install -r requirements-prod.txt
python scripts/download_models.py
python manage.py collectstatic --no-input
python manage.py migrate --no-input
