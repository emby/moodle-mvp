"""Konfigurer Moodle for å sende e-post via lokal SMTP-bru, og slå på
e-post-basert sjølvregistrering. Set òg admin-brukar sin e-post til
ADMIN_EMAIL frå .env. Køyrer SQL direkte mot MariaDB-containeren.
"""

from __future__ import annotations

import os
import subprocess
import sys

from dotenv import load_dotenv

DB_CONTAINER = "moodle-mvp-mariadb-1"
DB_NAME = "bitnami_moodle"
DB_USER = "bn_moodle"


def run_sql(sql: str, *, suppress_echo: bool = False) -> None:
    """Køyr SQL via docker exec. Bruker stdin for å unngå citat-trøbbel."""
    cmd = ["docker", "exec", "-i", DB_CONTAINER, "mariadb", "-u", DB_USER, DB_NAME]
    proc = subprocess.run(cmd, input=sql, text=True, capture_output=True, check=False)
    if proc.returncode != 0:
        print(f"SQL feila: {proc.stderr}", file=sys.stderr)
        sys.exit(2)
    if proc.stdout and not suppress_echo:
        print(proc.stdout, end="")


def upsert_config(name: str, value: str) -> None:
    """INSERT … ON DUPLICATE KEY UPDATE for mdl_config."""
    safe = value.replace("\\", "\\\\").replace("'", "''")
    run_sql(
        f"INSERT INTO mdl_config (name, value) VALUES ('{name}', '{safe}') "
        f"ON DUPLICATE KEY UPDATE value=VALUES(value);",
        suppress_echo=True,
    )


def main() -> int:
    load_dotenv()
    admin_email = os.getenv("ADMIN_EMAIL", "").strip()
    if not admin_email:
        print("FEIL: ADMIN_EMAIL manglar i .env", file=sys.stderr)
        return 1

    # SMTP-innstillingar → bridge på host:2525
    upsert_config("smtphosts", "host.docker.internal:2525")
    upsert_config("smtpsecure", "")
    upsert_config("smtpuser", "")
    upsert_config("smtppass", "")
    upsert_config("smtpmaxbulk", "1")
    upsert_config("noreplyaddress", "noreply@asteroid-yolo.exe.xyz")

    # Slå på e-post-basert sjølvregistrering
    upsert_config("registerauth", "email")
    upsert_config("auth", "email,manual")

    # Set admin-brukar sin e-post (ikkje skriv den ut)
    safe = admin_email.replace("'", "''")
    run_sql(f"UPDATE mdl_user SET email='{safe}' WHERE username='admin';", suppress_echo=True)

    # Slå på Moodle sin cron via køyring i container etterpå
    print("Moodle-konfigurasjon oppdatert (smtp, sjølvregistrering, admin-epost).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
