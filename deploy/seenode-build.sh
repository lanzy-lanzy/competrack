#!/bin/sh
set -eu

requirements=$(mktemp)
trap 'rm -f "$requirements"' EXIT

# PostgreSQL does not require the native MySQL driver or its build libraries.
sed '/^mysqlclient==/d' requirements.txt > "$requirements"
python -m pip install -r "$requirements" 'gunicorn==25.1.0' 'whitenoise==6.12.0'

DJANGO_SETTINGS_MODULE=scoring_system.settings DATABASE_URL= DB_ENGINE=sqlite python manage.py collectstatic --noinput
