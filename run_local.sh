#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

if [ ! -f .env ] && [ -f .env.local.example ]; then
    cp .env.local.example .env
fi

set -a
[ -f .env ] && source .env
set +a

export DJANGO_DEBUG="${DJANGO_DEBUG:-1}"
export DJANGO_SECRET_KEY="${DJANGO_SECRET_KEY:-dev-local-secret-key-change-for-prod}"
export DJANGO_HTTPS="${DJANGO_HTTPS:-0}"

python3 manage.py migrate --noinput
python3 manage.py runserver 127.0.0.1:8000
