"""Oppdater seksjons-summary-ar med inline-SVG og eit eksternt PD-bilete."""

from __future__ import annotations

import subprocess
import sys
import textwrap

DB_CONTAINER = "moodle-mvp-mariadb-1"
DB_NAME = "bitnami_moodle"
DB_USER = "bn_moodle"
COURSE_ID = 3


SVG_SPEECH = """
<svg width="140" height="80" viewBox="0 0 140 80" xmlns="http://www.w3.org/2000/svg"
     role="img" aria-label="Snakkeboble med ASK-symbol">
  <rect x="6" y="6" width="128" height="50" rx="10" fill="#e8f4fd" stroke="#1f6fbf" stroke-width="2"/>
  <polygon points="28,55 44,55 32,72" fill="#e8f4fd" stroke="#1f6fbf" stroke-width="2"/>
  <text x="70" y="36" font-family="sans-serif" font-size="20" font-weight="700"
        fill="#1f6fbf" text-anchor="middle">ASK</text>
</svg>
""".strip()

SVG_PEOPLE = """
<svg width="220" height="90" viewBox="0 0 220 90" xmlns="http://www.w3.org/2000/svg"
     role="img" aria-label="Tre personar i ulik alder">
  <g stroke="#444" stroke-width="2" stroke-linecap="round" fill="none">
    <circle cx="35" cy="22" r="10" fill="#ffd"/>
    <line x1="35" y1="32" x2="35" y2="60"/><line x1="35" y1="40" x2="22" y2="50"/>
    <line x1="35" y1="40" x2="48" y2="50"/><line x1="35" y1="60" x2="25" y2="80"/>
    <line x1="35" y1="60" x2="45" y2="80"/>
    <circle cx="110" cy="18" r="11" fill="#dfd"/>
    <line x1="110" y1="29" x2="110" y2="62"/><line x1="110" y1="38" x2="95" y2="50"/>
    <line x1="110" y1="38" x2="125" y2="50"/><line x1="110" y1="62" x2="100" y2="82"/>
    <line x1="110" y1="62" x2="120" y2="82"/>
    <circle cx="185" cy="24" r="9" fill="#fdd"/>
    <line x1="185" y1="33" x2="185" y2="58"/><line x1="185" y1="40" x2="174" y2="50"/>
    <line x1="185" y1="40" x2="196" y2="50"/><line x1="185" y1="58" x2="177" y2="78"/>
    <line x1="185" y1="58" x2="193" y2="78"/>
  </g>
</svg>
""".strip()

SVG_TOOLS = """
<svg width="260" height="90" viewBox="0 0 260 90" xmlns="http://www.w3.org/2000/svg"
     role="img" aria-label="Tre ASK-verktøy: nettbrett, peiketavle, teikn">
  <rect x="10" y="12" width="56" height="68" rx="6" fill="#333"/>
  <rect x="14" y="16" width="48" height="56" fill="#9cf"/>
  <circle cx="38" cy="76" r="2" fill="#777"/>
  <g font-family="sans-serif" font-size="10" fill="#1f6fbf" text-anchor="middle">
    <text x="26" y="34">jeg</text><text x="50" y="34">vil</text>
    <text x="26" y="52">ha</text><text x="50" y="52">mat</text>
  </g>
  <rect x="92" y="20" width="68" height="56" fill="#fce6c5" stroke="#a87436" stroke-width="2"/>
  <line x1="126" y1="20" x2="126" y2="76" stroke="#a87436" stroke-width="2"/>
  <g stroke="#888" stroke-width="1">
    <line x1="100" y1="32" x2="120" y2="32"/><line x1="100" y1="44" x2="120" y2="44"/>
    <line x1="100" y1="56" x2="120" y2="56"/><line x1="132" y1="32" x2="152" y2="32"/>
    <line x1="132" y1="44" x2="152" y2="44"/><line x1="132" y1="56" x2="152" y2="56"/>
  </g>
  <path d="M 195 50 Q 198 30 210 32 L 218 33 Q 224 34 224 40 L 224 56
           Q 230 50 234 56 L 234 74 Q 234 80 228 80 L 200 80
           Q 194 80 194 74 Z"
        fill="#ffd9b3" stroke="#a87445" stroke-width="2"/>
  <line x1="206" y1="80" x2="206" y2="88" stroke="#a87445" stroke-width="2"/>
</svg>
""".strip()

EARTH_IMG = (
    '<figure style="margin:1em 0;text-align:center">'
    '<img src="https://upload.wikimedia.org/wikipedia/commons/thumb/9/97/'
    'The_Earth_seen_from_Apollo_17.jpg/480px-The_Earth_seen_from_Apollo_17.jpg" '
    'alt="Jorda sett frå Apollo 17 (NASA, public domain)" '
    'style="max-width:320px;border-radius:6px"/>'
    '<figcaption style="font-size:0.85em;color:#666;margin-top:0.4em">'
    '«The Blue Marble» – NASA / Apollo 17 (public domain). '
    'Litt perspektiv mens du les ferdig.</figcaption></figure>'
)


SECTIONS = [
    (
        1,
        "Kva er ASK?",
        f"""
        <div style="float:right;margin:0 0 0.5em 1em">{SVG_SPEECH}</div>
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
        <div style="clear:both"></div>
        """,
    ),
    (
        2,
        "Kven har nytte av ASK?",
        f"""
        <div style="text-align:center;margin:0.5em 0">{SVG_PEOPLE}</div>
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
        3,
        "Uttrykksformer og verktøy",
        f"""
        <div style="text-align:center;margin:0.5em 0">{SVG_TOOLS}</div>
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
        4,
        "Vidare ressursar",
        f"""
        <p>Dette kurset er ein <em>kort introduksjon</em>. Når du har teke quizen nedanfor,
        peikar desse vidare til offisielt fagstoff:</p>
        <ul>
          <li><a href="https://www.statped.no/laringsressurser/sok/?fagomrade=ASK" target="_blank">
              Statped sine læringsressursar om ASK</a></li>
          <li><a href="https://www.statped.no/tema/sprak-og-tale/ask--alternativ-og-supplerende-kommunikasjon/" target="_blank">
              Statped sitt temaområde for ASK</a></li>
          <li><a href="https://www.isaac.no/" target="_blank">ISAAC Norge</a> – norsk
              foreining for alternativ og supplerande kommunikasjon</li>
          <li><a href="https://isaac-online.org/" target="_blank">ISAAC International</a></li>
        </ul>
        {EARTH_IMG}
        <p>Lokale PP-tenester og Statped kan vise vidare til utgreiing, opplæring og
        rettleiing for born, familiar og fagpersonar.</p>
        """,
    ),
]


def run_sql(sql: str) -> None:
    proc = subprocess.run(
        ["docker", "exec", "-i", DB_CONTAINER, "mariadb", "-u", DB_USER, DB_NAME],
        input=sql, text=True, capture_output=True, check=False,
    )
    if proc.returncode != 0:
        print(f"SQL feila: {proc.stderr}", file=sys.stderr)
        sys.exit(2)


def main() -> int:
    for section_num, name, html in SECTIONS:
        summary = textwrap.dedent(html).strip().replace("'", "''")
        safe_name = name.replace("'", "''")
        run_sql(
            f"UPDATE mdl_course_sections "
            f"SET name='{safe_name}', summary='{summary}', summaryformat=1 "
            f"WHERE course={COURSE_ID} AND section={section_num};"
        )
    print(f"Oppdaterte {len(SECTIONS)} seksjonar med bilete/SVG.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
