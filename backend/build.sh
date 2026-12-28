#!/usr/bin/env bash
# Render build script for the MiniSocial backend.
# Render runs this automatically on every push to the deploy branch.
set -o errexit  # stop on first error

pip install --upgrade pip
pip install -r requirements.txt

# Collect static files into the directory whitenoise will serve.
python manage.py collectstatic --no-input

# Apply database migrations.
# Render sets the DATABASE_URL env var when a Postgres database is attached.
# Our backend reads individual DB_* vars, which must be set in Render's
# "Environment" panel before the first deploy.
python manage.py migrate
