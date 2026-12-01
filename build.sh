#!/usr/bin/env bash
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
# NOTE: no `migrate` here — see the "no database" note below
