# Setup

Two ways to run: **Docker** (recommended, zero local dependencies) or a **local virtualenv**.

---

## Option A — Docker (recommended)

**Prerequisites:** Docker Desktop (with Docker Compose v2).

```bash
# From the project root:
python scripts/pick_port.py        # picks a free port 40000–49999, writes APP_PORT to .env
docker compose up -d --build       # build + run in the background
```

The printed URL (e.g. `http://localhost:49862`) is your app. First boot auto-runs migrations, collectstatic and `seed_demo`.

**No local Python?** Copy the env template and run:
```bash
cp .env.example .env               # ships with a default APP_PORT
docker compose up -d --build
```
If the default port is busy, edit `APP_PORT` in `.env` to any free value in 40000–49999.

Useful commands:
```bash
docker compose logs -f                                   # follow logs
docker compose exec web python manage.py createsuperuser # your own admin
docker compose exec web python manage.py seed_demo --reset
docker compose down                                      # stop (data persists in ./data)
```

---

## Option B — Local virtualenv

**Prerequisites:** Python 3.11 or 3.12 (Django 5.1 supports 3.10–3.13).

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt

python manage.py migrate
python manage.py seed_demo          # creates admin/admin123 + demo data
python manage.py runserver
# → http://127.0.0.1:8000
```

> Local runs read configuration from a `.env` file if present (via python-dotenv). Copy `.env.example` to `.env` to customize.

---

## Configuration reference

All settings are environment-driven with safe defaults (see `config/settings.py`).

| Variable | Default | Purpose |
|----------|---------|---------|
| `APP_PORT` | `48080` | Host port Docker publishes (container always listens on 8000) |
| `DJANGO_DEBUG` | `True` | Debug mode. Set `False` for production-style runs |
| `DJANGO_SECRET_KEY` | dev key | **Change for any real deployment** |
| `DJANGO_ALLOWED_HOSTS` | `*` | Comma-separated allowed hosts |
| `DJANGO_TIME_ZONE` | `UTC` | Server timezone |
| `SEED_DEMO` | `1` | Seed demo data on container boot (`0` to disable) |
| `TOOLKIT_MAX_BACKOFF_SECONDS` | `8` | Ceiling for a single retry backoff sleep |
| `DJANGO_SUPERUSER_USERNAME` / `_PASSWORD` / `_EMAIL` | — | If set, a superuser is created on boot |

## Verify the install

```bash
# Docker:
docker compose run --rm --entrypoint sh web -c "python manage.py test"
# Local:
python manage.py test
```

Expected: `Ran 40 tests ... OK`.
