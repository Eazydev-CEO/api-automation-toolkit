#!/usr/bin/env python
"""
Pick a guaranteed-free host port for the toolkit and record it in .env.

Rules (per the project brief):
  * Choose a random free port in the range 40000-49999.
  * The port must be 100% free before use — verified by actually binding it.
  * Never stop, kill, or reuse an existing process/port. We only *probe*.
  * Persist the choice as APP_PORT in .env, then print the final URL.

Usage:
    python scripts/pick_port.py            # pick & write APP_PORT to .env
    python scripts/pick_port.py --show     # just print the current APP_PORT
"""
from __future__ import annotations

import random
import socket
import sys
from pathlib import Path

PORT_MIN, PORT_MAX = 40000, 49999
ENV_PATH = Path(__file__).resolve().parent.parent / ".env"


def is_port_free(port: int) -> bool:
    """Return True only if the port is free on all the interfaces we care about."""
    for host in ("127.0.0.1", "0.0.0.0"):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 0)
            try:
                sock.bind((host, port))
            except OSError:
                return False
    return True


def pick_free_port(attempts: int = 200) -> int:
    """Randomly probe the range until a genuinely free port is found."""
    tried = set()
    while len(tried) < attempts:
        port = random.randint(PORT_MIN, PORT_MAX)
        if port in tried:
            continue
        tried.add(port)
        if is_port_free(port):
            return port
    raise RuntimeError("Could not find a free port in range after many attempts.")


def read_env() -> dict:
    values = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, _, val = line.partition("=")
                values[key.strip()] = val.strip()
    return values


def write_env(values: dict) -> None:
    lines = [f"{key}={val}" for key, val in values.items()]
    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def current_port() -> str | None:
    return read_env().get("APP_PORT")


def main() -> int:
    if "--show" in sys.argv:
        port = current_port()
        if port:
            print(port)
            return 0
        print("APP_PORT is not set. Run without --show to pick one.", file=sys.stderr)
        return 1

    values = read_env()
    existing = values.get("APP_PORT")

    # Reuse an existing choice only if it is still free; otherwise pick a new one.
    if existing and existing.isdigit() and is_port_free(int(existing)):
        port = int(existing)
        note = "reused (still free)"
    else:
        port = pick_free_port()
        note = "newly selected"

    # Preserve any other keys already in .env; sensible defaults otherwise.
    values.setdefault("DJANGO_DEBUG", "True")
    values.setdefault("SEED_DEMO", "1")
    values.setdefault("DJANGO_SECRET_KEY", "django-insecure-" + "".join(
        random.choice("abcdefghijklmnopqrstuvwxyz0123456789") for _ in range(40)
    ))
    values["APP_PORT"] = str(port)
    write_env(values)

    print(f"APP_PORT={port} ({note})")
    print(f"URL: http://localhost:{port}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
