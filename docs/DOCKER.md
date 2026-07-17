# Docker

The toolkit runs fully in Docker. This document explains the container design and the **dynamic free-port strategy**.

## Files

| File | Role |
|------|------|
| `Dockerfile` | `python:3.12-slim` image; installs deps, copies source, normalizes the entrypoint line endings, runs as an entrypoint + gunicorn CMD |
| `docker-compose.yml` | One `web` service; publishes `${APP_PORT}:8000`; mounts `./data` for SQLite persistence; healthcheck on the login page |
| `entrypoint.sh` | On every boot: migrate → collectstatic → (optional) seed_demo → (optional) createsuperuser → exec gunicorn |
| `.dockerignore` | Keeps build context lean (excludes venvs, caches, local db, staticfiles) |
| `scripts/pick_port.py` | Selects a guaranteed-free host port and writes `APP_PORT` to `.env` |

## Port strategy (as required)

- A **random free port in `40000–49999`** is chosen.
- The port is **verified 100% free** by actually binding it on `127.0.0.1` and `0.0.0.0` before use.
- **No existing process or container is ever stopped, killed, or reused.** The script only *probes*.
- If a candidate port is busy, another is picked automatically.
- The choice is saved as `APP_PORT` in `.env`, and the final URL is printed:

```bash
$ python scripts/pick_port.py
APP_PORT=49862 (newly selected)
URL: http://localhost:49862
```

`docker-compose.yml` reads `APP_PORT` and maps it to the container's port 8000.

## Run

```bash
python scripts/pick_port.py
docker compose up -d --build
# open the printed http://localhost:<APP_PORT>
```

## Operate

```bash
docker compose ps                 # status + published port
docker compose logs -f            # follow logs
docker compose exec web sh        # shell into the container
docker compose restart web        # restart
docker compose down               # stop & remove the container (./data persists)
```

To wipe the database and start clean, remove the host bind-mount directory (there
are no named volumes to prune, so `docker compose down -v` would **not** delete it):

```bash
rm -rf ./data                     # Windows PowerShell: Remove-Item -Recurse -Force .\data
# …or reset just the demo rows, leaving the schema intact:
docker compose exec web python manage.py seed_demo --reset
```

## How the image boots

```
entrypoint.sh
 ├─ python manage.py migrate --noinput
 ├─ python manage.py collectstatic --noinput
 ├─ [SEED_DEMO=1] python manage.py seed_demo        # also creates admin/admin123
 ├─ [DJANGO_SUPERUSER_* set] createsuperuser --noinput
 └─ exec gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

## Static files

`collectstatic` gathers assets to `/app/staticfiles`, and **WhiteNoise** serves them under gunicorn (compressed), so the app is self-contained — no separate web server or CDN required. Chart.js is vendored locally, so charts render offline.

## Persistence

SQLite lives at `/app/data/db.sqlite3`, bind-mounted to `./data` on the host, so data survives `docker compose down`. Because persistence uses a **bind mount** rather than a named volume, deleting `./data/db.sqlite3` is what gives you a clean slate. To reset only the demo rows, run `docker compose exec web python manage.py seed_demo --reset`.

## Notes

- `DJANGO_DEBUG` defaults to `True` — appropriate for a local developer tool. Set it to `False` (and a strong `DJANGO_SECRET_KEY`) for any shared deployment.
- The line-ending normalization step (`sed -i 's/\r$//'`) means the image builds correctly even when the repo is checked out on Windows.
