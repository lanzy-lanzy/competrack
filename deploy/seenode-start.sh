#!/bin/sh
set -eu

: "${DATABASE_URL:?Set the persistent PostgreSQL connection URL}"
: "${DJANGO_SECRET_KEY:?Set a stable Django secret key}"
export DJANGO_SETTINGS_MODULE=scoring_system.seenode_settings

python manage.py migrate --noinput
python manage.py bootstrap_admin --warn-on-invalid
exec gunicorn scoring_system.wsgi:application --bind "0.0.0.0:${PORT:-8000}" --workers 1 --threads 4
