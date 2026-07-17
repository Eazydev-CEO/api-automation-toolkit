#!/bin/sh
# ── Container entrypoint ────────────────────────────────────────────────────
# Prepares the app on every boot, then hands off to the CMD (gunicorn).
set -e

echo "▶ Applying database migrations…"
python manage.py migrate --noinput

echo "▶ Collecting static files…"
python manage.py collectstatic --noinput --clear >/dev/null 2>&1 || python manage.py collectstatic --noinput

# Optionally seed demo data on first boot (idempotent; creates admin/admin123).
if [ "${SEED_DEMO:-1}" = "1" ]; then
  echo "▶ Seeding demo data…"
  python manage.py seed_demo || echo "  (seed_demo skipped or already applied)"
fi

# Optionally create a superuser from env vars (non-interactive).
if [ -n "${DJANGO_SUPERUSER_USERNAME:-}" ] && [ -n "${DJANGO_SUPERUSER_PASSWORD:-}" ]; then
  echo "▶ Ensuring superuser '${DJANGO_SUPERUSER_USERNAME}' exists…"
  python manage.py createsuperuser --noinput \
    --username "${DJANGO_SUPERUSER_USERNAME}" \
    --email "${DJANGO_SUPERUSER_EMAIL:-admin@toolkit.local}" 2>/dev/null || true
fi

echo "▶ Starting application server…"
exec "$@"
