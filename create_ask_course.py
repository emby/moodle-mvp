"""Opprett kurset 'Innføring i ASK' via Moodle REST API, og fyll inn
seksjonsinnhald direkte i databasen (det er ein pragmatisk MVP-snarveg
fordi core REST API har avgrensa støtte for seksjonsredigering).

Aktiverer òg sjølv-innskriving (enrol_self) slik at registrerte
brukarar kan melde seg på utan administrator.
"""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap
import time

from dotenv import load_dotenv

from moodle_builder import MoodleAPIError, call_moodle

DB_CONTAINER = "moodle-mvp-mariadb-1"
DB_NAME = "bitnami_moodle"
DB_USER = "bn_moodle"

COURSE_SHORTNAME = "ask-intro-001"
COURSE_FULLNAME = "Innføring i ASK"

SECTIONS: list[tuple[str, str]] = [
    (
        "Kva er ASK?",
        """
        <p><strong>ASK</strong> står for <em>Alternativ og Supplerande Kommunikasjon</em>.
        Det er ein samleterm for alle måtar å kommunisere på som kjem
        <em>i staden for</em> (alternativ) eller <em>i tillegg til</em> (supplerande) talespråk.</p>
        <ul>
          <li><strong>Alternativ:</strong> nytta når personen ikkje har funksjonell tale.</li>
          <li><strong>Supplerande:</strong> nytta saman med tale for å støtte forståing eller uttrykk.</li>
        </ul>
        <p>ASK kan vere kroppslege uttrykk (gestar, mimikk, teikn), grafiske symbol (bilete,
        skrift, Bliss, PCS, Widgit) eller hjelpemiddel med tale (talemaskiner, app-ar,
        augestyring).</p>
        """,
    ),
    (
        "Kven har nytte av ASK?",
        """
        <p>ASK er aktuelt for personar i alle aldrar som har utfordringar med å
        uttrykkje seg eller forstå talespråk. Døme på grupper:</p>
        <ul>
          <li>Born og vaksne med medfødde tilstandar som cerebral parese, autismespekterforstyrring,
              utviklingshemming eller språkvanskar.</li>
          <li>Personar med erverva skadar eller sjukdommar – t.d. afasi etter slag, ALS,
              traumatisk hjerneskade.</li>
          <li>Personar med mellombelse behov, t.d. etter operasjon eller på intensivavdeling.</li>
        </ul>
        <p><em>Retten til kommunikasjon er ein menneskerett.</em> Tilgang til ASK handlar om å
        gjere det mogeleg å delta, ta val og bli forstått.</p>
        """,
    ),
    (
        "Uttrykksformer og verktøy",
        """
        <p>ASK-verktøy blir gjerne delt inn etter om dei treng teknisk hjelpemiddel:</p>
        <h4>Utan hjelpemiddel</h4>
        <ul>
          <li>Norsk med teiknstøtte (NMT) / handteikn</li>
          <li>Gestar, mimikk, blikkretning</li>
        </ul>
        <h4>Med hjelpemiddel utan tale</h4>
        <ul>
          <li>Peiketavler og kommunikasjonsbøker</li>
          <li>Symbolsystem: PCS, Widgit, Bliss, foto, skrift</li>
          <li>Kommunikasjonspass (kort presentasjon av personen)</li>
        </ul>
        <h4>Med hjelpemiddel med tale</h4>
        <ul>
          <li>Talemaskiner og app-ar (t.d. Grid, TouchChat, Snap Core First)</li>
          <li>Augestyring (t.d. Tobii) for personar med store motoriske utfordringar</li>
        </ul>
        <p><strong>Modellering</strong> – at kommunikasjonspartnaren sjølv bruker ASK
        saman med tale – er ein av dei viktigaste føresetnadene for at brukaren skal
        ta i bruk symbol og uttrykk.</p>
        """,
    ),
    (
        "Vidare ressursar",
        """
        <p>Dette kurset er ein <em>kort introduksjon</em>. For utdjuping, fagstoff og
        konkrete ressursar, sjå:</p>
        <ul>
          <li><a href="https://www.statped.no/laringsressurser/sok/?fagomrade=ASK" target="_blank">
              Statped sine læringsressursar om ASK</a></li>
          <li><a href="https://www.statped.no/tema/sprak-og-tale/ask--alternativ-og-supplerende-kommunikasjon/" target="_blank">
              Statped sitt temaområde for ASK</a></li>
          <li><a href="https://www.isaac.no/" target="_blank">ISAAC Norge</a> – norsk
              foreining for alternativ og supplerande kommunikasjon</li>
          <li><a href="https://isaac-online.org/" target="_blank">ISAAC International</a></li>
        </ul>
        <p>Lokale PP-tenester og Statped kan vise vidare til utgreiing, opplæring og
        rettleiing for born, familiar og fagpersonar.</p>
        """,
    ),
]


def run_sql(sql: str) -> str:
    proc = subprocess.run(
        ["docker", "exec", "-i", DB_CONTAINER, "mariadb", "-N", "-B", "-u", DB_USER, DB_NAME],
        input=sql,
        text=True,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"SQL feila: {proc.stderr}")
    return proc.stdout


def find_or_create_course(token: str) -> int:
    """Returner course id; lag kurset om det ikkje finst."""
    courses = call_moodle(token, "core_course_get_courses")
    for c in courses:
        if c.get("shortname") == COURSE_SHORTNAME:
            print(f"Kurs finst frå før: id={c['id']}")
            return c["id"]

    intro_html = textwrap.dedent(
        """
        <p>Velkomen til <strong>Innføring i ASK</strong> – eit kort, grunnleggande kurs
        som introduserer deg for Alternativ og Supplerande Kommunikasjon.</p>
        <p>Gå gjennom dei fire seksjonane i rekkefylgje. Heile kurset tek 10–15 minutt
        å lese. Lenkjer til <a href="https://www.statped.no/" target="_blank">statped.no</a>
        i siste seksjon peikar vidare til offisielt fagstoff.</p>
        """
    ).strip()

    created = call_moodle(
        token,
        "core_course_create_courses",
        {
            "courses": [
                {
                    "fullname": COURSE_FULLNAME,
                    "shortname": COURSE_SHORTNAME,
                    "categoryid": 1,
                    "summary": intro_html,
                    "summaryformat": 1,
                    "format": "topics",
                    "numsections": len(SECTIONS),
                    "visible": 1,
                }
            ]
        },
    )
    cid = created[0]["id"]
    print(f"Kurs oppretta: id={cid}")
    return cid


def populate_sections(course_id: int) -> None:
    for idx, (name, html) in enumerate(SECTIONS, start=1):
        summary = textwrap.dedent(html).strip().replace("'", "''")
        safe_name = name.replace("'", "''")
        run_sql(
            f"UPDATE mdl_course_sections "
            f"SET name='{safe_name}', summary='{summary}', summaryformat=1 "
            f"WHERE course={course_id} AND section={idx};"
        )
    print(f"Fylte inn {len(SECTIONS)} seksjonar.")


def ensure_self_enrolment(course_id: int) -> None:
    """Aktiver enrol_self for kurset. Moodle opprettar gjerne ein deaktivert
    instans automatisk; vi oppdaterer den, eller legg til ein ny."""
    existing = run_sql(
        f"SELECT id FROM mdl_enrol WHERE courseid={course_id} AND enrol='self';"
    ).strip()
    if existing:
        run_sql(
            f"UPDATE mdl_enrol SET status=0, roleid=5 "
            f"WHERE courseid={course_id} AND enrol='self';"
        )
        print("Sjølv-innskriving aktivert (eksisterande instans).")
        return
    now = int(time.time())
    run_sql(
        "INSERT INTO mdl_enrol "
        "(enrol, status, courseid, sortorder, name, enrolperiod, enrolstartdate, "
        " enrolenddate, expirynotify, expirythreshold, notifyall, password, cost, "
        " currency, roleid, customint1, customint2, customint3, customint4, customint5, "
        " customint6, customint7, customint8, customchar1, customchar2, customchar3, "
        " customdec1, customdec2, customtext1, customtext2, customtext3, customtext4, "
        " timecreated, timemodified) "
        "VALUES "
        f"('self', 0, {course_id}, 3, 'Sjølv-innskriving (Student)', 0, 0, "
        # status=0 (aktivert), customint6=1 (nye påmeldingar tillatne)
        " 0, 0, 0, 0, NULL, NULL, "
        " NULL, 5, NULL, NULL, NULL, NULL, NULL, "
        " 1, NULL, NULL, NULL, NULL, NULL, "
        " NULL, NULL, NULL, NULL, NULL, NULL, "
        f"{now}, {now});"
    )
    print("La til enrol_self-instans (rolle: student, ingen kode).")


def main() -> int:
    load_dotenv()
    token = os.getenv("MOODLE_TOKEN", "").strip()
    if not token:
        print("FEIL: MOODLE_TOKEN manglar i .env", file=sys.stderr)
        return 1

    try:
        course_id = find_or_create_course(token)
    except MoodleAPIError as exc:
        print(f"Moodle API-feil: {exc}", file=sys.stderr)
        return 2

    populate_sections(course_id)
    ensure_self_enrolment(course_id)

    print()
    print(f"Ferdig. Kurset er tilgjengeleg på:")
    print(f"  http://localhost:8080/course/view.php?id={course_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
