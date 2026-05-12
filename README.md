# Moodle MVP – automatisk kurs-generering

MVP som demonstrerer korleis ein kan generere Moodle-kurs programmatisk:
oppretting via Moodle sitt REST API, supplert med PHP-CLI og direkte
SQL der core-API-et ikkje strekk til. Køyrer i Docker på ein exe.dev VM.

Demokurset som blir bygd heiter **Innføring i ASK** (Alternativ og
Supplerande Kommunikasjon) og inneheld fire seksjonar med tekst,
inline-SVG-illustrasjonar, eit eksternt PD-bilete og ein fleirvalsquiz.

## Arkitektur

```
┌──────────────────┐    SMTP    ┌──────────────────┐    HTTP    ┌──────────────┐
│  Moodle 4.3      │ ────────►  │  smtp-bridge     │ ────────► │ exe.dev      │
│  (bitnamilegacy) │            │  (aiosmtpd)      │           │ email gateway│
└──────┬───────────┘            └──────────────────┘           └──────────────┘
       │ DB
       ▼
┌──────────────┐                  ┌──────────────────────────────────┐
│  MariaDB     │  ◄── SQL ──────  │  Python-skript (REST + dotenv)   │
│  10.11       │                  │  + PHP-CLI for quiz-oppretting   │
└──────────────┘                  └──────────────────────────────────┘
```

Tre lag av kontroll, kvar med sitt bruksområde:

| Lag         | Verktøy                           | Brukstilfelle i denne MVP-en                |
|-------------|-----------------------------------|---------------------------------------------|
| Nett-API    | Moodle REST + token               | Oppretting og oppdatering av kurs           |
| Server-CLI  | PHP via `docker exec moodle`      | Quiz og spørsmålsbank (REST manglar støtte) |
| Datalag     | Direkte SQL via MariaDB-container | Seksjonsinnhald, sjølv-innskriving, config  |

## Filer

| Fil                      | Føremål                                                                    |
|--------------------------|----------------------------------------------------------------------------|
| `docker-compose.yml`     | Tre tenester: `mariadb`, `moodle`, `smtp-bridge`.                          |
| `requirements.txt`       | Python-avhengnader: `requests`, `python-dotenv`.                           |
| `.env`                   | `MOODLE_TOKEN` og `ADMIN_EMAIL`. **Ikkje sjekka inn.**                     |
| `moodle_builder.py`      | Basis REST-klient (`call_moodle`, `MoodleAPIError`) + testkurs-funksjon.   |
| `setup_moodle_email.py`  | Set SMTP-host, slår på e-post-sjølvregistrering, oppdaterer admin-e-post. |
| `create_ask_course.py`   | Opprettar «Innføring i ASK» via REST, fyller seksjonar via SQL, aktiverer sjølv-innskriving. |
| `enhance_sections.py`    | Oppdaterer seksjons-summaries med inline-SVG og eit eksternt PD-bilete.    |
| `create_quiz.php`        | Bootstraper Moodle frå CLI og opprettar quiz + 5 spørsmål via interne API-ar. |
| `smtp_bridge.py`         | SMTP-server (port 2525) som rerouter alle e-postar til `OWNER_EMAIL` via exe.dev sin HTTP-e-post-gateway. |

## Føresetnader

- Linux-VM med Docker og Docker Compose v2.
- exe.dev-konto og VM med send-email-funksjonen aktivert (sjå
  [exe.dev/docs/send-email](https://exe.dev/docs/send-email.md)).
- Python 3.12+ for skripta (vi nyttar venv).

## Oppsett (kortversjon)

```bash
# 1. Klargjer .env
echo "MOODLE_TOKEN=" > .env
echo "ADMIN_EMAIL=<di-e-post>" >> .env

# 2. Start containerane
docker compose up -d

# 3. Lag Python-miljø
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# 4. Manuelt i Moodle-admin (eingongs):
#    - Aktiver web services + REST-protokoll
#    - Lag External service «MVP Course Builder» med funksjonane:
#        core_course_create_courses
#        core_course_get_courses
#        core_course_update_courses
#    - Lag token, lim inn i .env som MOODLE_TOKEN

# 5. Konfigurer e-post + sjølvregistrering
.venv/bin/python setup_moodle_email.py

# 6. Bygg ASK-kurset
.venv/bin/python create_ask_course.py
.venv/bin/python enhance_sections.py

# 7. Quiz (køyrer inni moodle-containeren)
docker cp create_quiz.php moodle-mvp-moodle-1:/tmp/create_quiz.php
docker exec moodle-mvp-moodle-1 su -s /bin/bash daemon \
    -c "php /tmp/create_quiz.php"

# 8. Tøm Moodle-cache
docker exec moodle-mvp-moodle-1 su -s /bin/bash daemon \
    -c "php /opt/bitnami/moodle/admin/cli/purge_caches.php"
```

Eksponer port 8080 frå lokalmaskin (ikkje VM):

```bash
ssh exe.dev share port asteroid-yolo 8080
# https://asteroid-yolo.exe.xyz/
```

## Problemstillingar vi støytte på

### Bitnami-bilete på Docker Hub

`bitnami/mariadb:10.11` og `bitnami/moodle:4.3` er flytta. Vi peikar
no på `bitnamilegacy/mariadb:10.11` og `bitnamilegacy/moodle:4.3`.
Det er ein midlertidig løysing – for produksjon bør ein bygge eige
image eller migrere til ein nyare versjon.

### exe.dev send-email gjev ikkje SMTP

exe.dev sin gateway er ein HTTP-POST-endepunkt (ikkje SMTP), og
mottakar må vere VM-eigaren eller eit team-medlem. Moodle ventar SMTP.
Løysing: ein lokal Python-`aiosmtpd`-bru på port 2525 som tek imot
SMTP frå Moodle og POST-ar til `/gateway/email/send`. Bruen rerouter
alle utgåande meldingar til `OWNER_EMAIL` (frå `.env`) sidan
gatewayen avviser andre mottakarar. Følgjene:

- Sjølvregistrering fungerer, men *alle* stadfestingar går til admin.
- Andre brukarar må stadfestast manuelt eller via SQL etterpå
  (`UPDATE mdl_user SET confirmed=1 WHERE username='…';`).

For ekte produksjon: bruk ein vanleg SMTP-server med eige domene.

### Core REST manglar støtte for seksjonsinnhald og quiz

Moodle 4.x REST API har avgrensa muligheiter til å redigere
seksjonsnamn/-tekst og til å opprette quizar med spørsmålsbank.
Vi løyste det slik:

- **Seksjonar:** direkte SQL mot `mdl_course_sections`. Pragmatisk
  for MVP, men eit kjapp og spesialisert reint-skinn ville vore eit
  Moodle-plugin (t.d. `local_wsmanagesections`) som eksponerer
  seksjons-CRUD som ekstra web service-funksjonar.
- **Quiz:** PHP CLI inni moodle-containeren som kallar Moodle sine
  interne funksjonar (`add_moduleinfo`, `quiz_add_quiz_question`,
  `question_bank::get_qtype('multichoice')->save_question(...)`).
  Dette er den «riktige» måten i Moodle si arkitektur, men krev
  filsystemtilgang til Moodle-vert.

### Alternativ vi diskuterte men ikkje brukte

- **Moosh (Moodle Shell)**: CLI med innebygde kommandoar for
  course/user/activity-CRUD. Ville erstatta både SQL- og PHP-snarvegane
  våre med eitt kommandolinjeverktøy. Krev installasjon i containeren.
- **IMS Common Cartridge / `.imscc`**: Standard pakkeformat for
  portabelt kursinnhald. Kan lese inn til Moodle (og Canvas/Blackboard).
  Krev XML-manifest, QTI-format for quizar, og at CC-import-pluginet er
  aktivert. Ville fjerna behovet for *både* SQL og PHP, mot kost av
  meir avansert byggjeprosess.
- **SCORM**: Pakkeformat med runtime-tracking-API. Overkill for reint
  informativt innhald, men relevant viss vi vil rapportere progresjon
  per modul i eit eksternt LMS.
- **Moodle Backup (`.mbz`)**: Moodle-spesifikt zip-format. Enklare
  enn CC, men ikkje portabelt mellom LMS.

Sjå seksjonen «Vegen vidare» under for kva som bør prioriterast.

### Copyright

Innhaldet i ASK-kurset er originalt skrive for denne MVP-en. Ingen
tekst er kopiert frå statped.no; lenkjer i siste seksjon peikar
vidare til offisielle ressursar. Apollo 17-biletet er public domain
(NASA, via Wikimedia Commons).

## Tilgang for andre

Sjå [exe.dev/docs/proxy.md](https://exe.dev/docs/proxy.md).
Privat: `ssh exe.dev share port asteroid-yolo 8080`.
Offentleg: `ssh exe.dev share set-public asteroid-yolo`.
For produksjon bør Moodle deployerast utanfor exe.dev-sandkassen med
eige domene, TLS-sertifikat og ein ekte SMTP-server.

## Vegen vidare

1. **Erstatt SQL-snarvegane med Moodle-plugin eller Moosh.** Då blir
   heile flyten reproduserbar og kan køyrast frå CI.
2. **Bygg ein Common Cartridge-eksportør.** Kursinnhald som
   versjonerbart artefakt, importerbart i fleire LMS-ar.
3. **Skikkelig SMTP-relé.** I dag rerouter bridgen alle e-postar til
   admin – ein blokkar for fleirbrukar-test.
4. **Idempotente skript.** `create_ask_course.py` er idempotent, men
   `create_quiz.php` opprettar quiz på nytt kvar gong. Bør sjekke om
   modulen finst frå før.
5. **Tester.** Kvar bygg-blokk (REST, SMTP, quiz) bør ha smoke-testar
   som verifiserer at flyten fungerer ende-til-ende.
6. **Sikkerheit:** ALLOW_EMPTY_PASSWORD=yes er kun forsvarleg lokalt;
   før det flytt ut av sandkassa må MariaDB få ekte passord, Moodle
   admin må bytte passord, og web-service-token bør rotere.

## Lisens

Denne MVP-en er skrive som demonstrasjon og er ikkje lisensiert for
gjenbruk utan eksplisitt avtale.
