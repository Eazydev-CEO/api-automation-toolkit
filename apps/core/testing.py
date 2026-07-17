"""
Test doubles for the HTTP layer.

These let the whole retry/backoff engine and everything built on top of it be
tested deterministically without touching the network — a scripted queue of
responses/exceptions is fed to a fake ``requests.Session``.
"""
from __future__ import annotations

import json as _json
from typing import Any

import requests


class FakeResponse:
    """Minimal stand-in for ``requests.Response``."""

    def __init__(self, status_code: int = 200, json_body: Any = None, text: str = "", headers: dict | None = None):
        self.status_code = status_code
        self.headers = headers or {"Content-Type": "application/json"}
        if json_body is not None:
            self._body = _json.dumps(json_body)
            self._json = json_body
        else:
            self._body = text
            self._json = None

    @property
    def ok(self) -> bool:
        return 200 <= self.status_code < 400

    @property
    def text(self) -> str:
        return self._body

    @property
    def content(self) -> bytes:
        return self._body.encode("utf-8")

    def json(self):
        if self._json is None:
            raise ValueError("No JSON body")
        return self._json


class FakeSession:
    """
    A ``requests.Session`` replacement driven by a scripted list of outcomes.

    Each outcome is either a :class:`FakeResponse` (returned) or an ``Exception``
    instance (raised) — modelling transient failures. The last outcome repeats
    if more requests are made than outcomes provided.
    """

    def __init__(self, outcomes: list):
        self.outcomes = list(outcomes)
        self.calls: list[dict] = []

    def request(self, method, url, **kwargs):
        self.calls.append({"method": method, "url": url, **kwargs})
        index = min(len(self.calls) - 1, len(self.outcomes) - 1)
        outcome = self.outcomes[index]
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def timeout_error(msg="timed out"):
    return requests.exceptions.Timeout(msg)


def connection_error(msg="connection refused"):
    return requests.exceptions.ConnectionError(msg)
