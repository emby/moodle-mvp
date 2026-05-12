"""Moodle MVP — opprett kurs via REST API."""

from __future__ import annotations

import os
import sys
from typing import Any

import requests
from dotenv import load_dotenv

MOODLE_URL = "http://localhost:8080/webservice/rest/server.php"


class MoodleAPIError(RuntimeError):
    """Heva når Moodle returnerer ein exception/feil i responsen."""


def _flatten(payload: Any, prefix: str = "") -> dict[str, str]:
    """Gjer nøsta dict/list om til Moodle sitt flate form-format.

    Moodle ventar parametrar som t.d. ``courses[0][fullname]=Test``.
    """
    out: dict[str, str] = {}
    if isinstance(payload, dict):
        for key, value in payload.items():
            new_key = f"{prefix}[{key}]" if prefix else str(key)
            out.update(_flatten(value, new_key))
    elif isinstance(payload, list):
        for idx, value in enumerate(payload):
            new_key = f"{prefix}[{idx}]"
            out.update(_flatten(value, new_key))
    else:
        out[prefix] = str(payload)
    return out


def call_moodle(token: str, wsfunction: str, params: dict[str, Any] | None = None) -> Any:
    """Kall ein Moodle REST API-funksjon via POST og returner parsa JSON."""
    data = {
        "wstoken": token,
        "wsfunction": wsfunction,
        "moodlewsrestformat": "json",
    }
    if params:
        data.update(_flatten(params))

    response = requests.post(MOODLE_URL, data=data, timeout=30)
    response.raise_for_status()
    result = response.json()

    if isinstance(result, dict) and result.get("exception"):
        raise MoodleAPIError(
            f"{result.get('errorcode', 'unknown')}: {result.get('message', '')}"
            f" — {result.get('debuginfo', '')}".strip(" —")
        )
    return result


def create_test_course(token: str) -> dict[str, Any]:
    """Opprett eit testkurs via ``core_course_create_courses``."""
    params = {
        "courses": [
            {
                "fullname": "MVP Testkurs",
                "shortname": "mvp-test-001",
                "categoryid": 1,
                "summary": "Automatisk oppretta testkurs frå moodle_builder.py",
                "summaryformat": 1,
            }
        ]
    }
    created = call_moodle(token, "core_course_create_courses", params)
    return created[0] if isinstance(created, list) and created else created


def main() -> int:
    load_dotenv()
    token = os.getenv("MOODLE_TOKEN", "").strip()
    if not token:
        print("FEIL: MOODLE_TOKEN er ikkje sett i .env", file=sys.stderr)
        return 1

    try:
        course = create_test_course(token)
    except MoodleAPIError as exc:
        print(f"Moodle API-feil: {exc}", file=sys.stderr)
        return 2
    except requests.RequestException as exc:
        print(f"HTTP-feil mot Moodle: {exc}", file=sys.stderr)
        return 3

    print("Kurs oppretta:")
    print(f"  id:        {course.get('id')}")
    print(f"  shortname: {course.get('shortname')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
