#!/bin/sh
set -eu
export DJANGO_SETTINGS_MODULE=project.staging_settings
python project/manage.py migrate --noinput
BIH_DS201_MODULE00_PILOT_USER_IDS="$(python project/staging_bootstrap.py)"
export BIH_DS201_MODULE00_PILOT_USER_IDS
export BIH_DS201_MODULE00_LABS_ENABLED=true
python project/staging_http_acceptance.py
exec gunicorn --chdir project project.staging_wsgi:application --bind "0.0.0.0:${PORT:-10000}" --workers 1 --threads 2 --timeout 90
