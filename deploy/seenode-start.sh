#!/bin/sh
set -eu

export DB_ENGINE=sqlite
export DJANGO_SETTINGS_MODULE=scoring_system.seenode_settings

# The key can be ephemeral too because sessions live in the SQLite database.
if [ -z "${DJANGO_SECRET_KEY:-}" ]; then
    DJANGO_SECRET_KEY=$(python -c 'from secrets import token_urlsafe; print(token_urlsafe(64))')
    export DJANGO_SECRET_KEY
fi

python manage.py migrate --noinput
exec gunicorn scoring_system.wsgi:application --bind 0.0.0.0:8000 --workers 1 --threads 4
