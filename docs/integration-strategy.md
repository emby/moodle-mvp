# Integrasjonsstrategi: når bør vi byggje meir enn vi har?

Dette notatet samanfattar diskusjonen om kva som er rett verktøy for å
generere og vedlikehalde Moodle-kurs programmatisk. Det utvidar
README sin korte omtale av alternativ, og er meint som ein bakgrunns-
referanse når vi vurderer å investere meir enn det MVP-en gjer i dag.

## TL;DR

| Behov                                          | Verktøy                                    |
|------------------------------------------------|--------------------------------------------|
| Éingongs-MVP, du sit på serveren               | Core REST + PHP CLI + SQL (det vi har no)  |
| Same operasjon, mange gonger, fjernt           | **Local plugin med custom REST**           |
| Innhald skal flyttast mellom LMS-ar            | IMS Common Cartridge (`.imscc`)            |
| Reint-Moodle-arkiv / kursmaler                 | Moodle Backup (`.mbz`)                     |
| Tracking av modul-progresjon i eksternt LMS    | SCORM 1.2 / 2004                           |
| Lokal scripting på Moodle-vert                 | Moosh                                      |

Ingen av desse er ein sølvkule. Hovudbodskapen er: vel verktøy etter
om du er **lokal vs fjern**, **éingongs vs gjentakande**, og om du
treng **portabilitet** mellom LMS-ar.

## Bakgrunn: kva manglar i core REST?

I løpet av MVP-en støytte vi på fleire ting Moodle sitt innebygde
REST API ikkje gjer godt:

- **Seksjonsinnhald.** `core_course_*` kan opprette og oppdatere
  kurs-metadata, men ikkje setje namn/HTML på enkeltseksjonar.
  Workaround: SQL mot `mdl_course_sections`.
- **Quiz og spørsmålsbank.** Det finst `mod_quiz_*`-WS-funksjonar for å
  *ta* quizar, men ikkje for å *opprette* dei. Workaround: PHP-CLI i
  containeren som kallar `add_moduleinfo` og
  `question_bank::get_qtype('multichoice')->save_question(...)`.
- **Enrolment-konfigurasjon.** `enrol_*`-WS dekkjer påmelding av brukarar,
  ikkje aktivering av enrol-plugin-instansar på kurs. Workaround: SQL
  mot `mdl_enrol`.
- **Bruker-stadfesting og konfig.** `core_user_*` opprettar brukarar,
  men kan ikkje setje `confirmed=1` direkte; vi skreiv SQL.

Alle desse er løysbare på ein meir profesjonell måte enn snarvegane vi
brukte. Spørsmålet er kva som lønnar seg.

## Local plugin med custom REST

### Mekanikken

Eit `local_*`-plugin i `/local/<navn>/` har desse byggjeklossane:

- `version.php` — komponent-versjon, avhengnader (Moodle-versjon, andre plugins)
- `db/services.php` — definerer dine eigne web service-funksjonar
  (namn, klasse, capabilities)
- `db/access.php` — eventuelle eigne capabilities
- `classes/external/<funksjon>.php` — sjølve funksjonen, som arvar
  `core_external\external_api`
- `lang/en/local_<navn>.php` — språk-strengar

Etter installering (`admin/cli/upgrade.php`) er funksjonane synlege i
**Site administration → Server → Web services → API documentation**,
og kan kallast over `webservice/rest/server.php` med same token som
core-funksjonar.

### Kva det løyser for vår MVP

Plugin-funksjonen din kan kalle nøyaktig dei same interne Moodle-API-a
vi alt brukte frå PHP CLI – men eksponere dei som ein REST-endpoint
med skreddarsydd JSON-skjema, transaksjonsstøtte og rettighetskontroll:

| Snarveg i dag                                  | Plugin-endpoint                                   |
|------------------------------------------------|---------------------------------------------------|
| SQL mot `mdl_course_sections`                  | `local_mvp_set_section(courseid, num, name, html)`|
| `docker exec moodle php create_quiz.php`       | `local_mvp_create_quiz(courseid, questions[])`    |
| SQL mot `mdl_enrol`                            | `local_mvp_enable_self_enrol(courseid, roleid)`   |
| `UPDATE mdl_user SET confirmed=1`              | `local_mvp_confirm_user(username)`                |
| Fleire REST-kall i sekvens                     | `local_mvp_create_course_tree(payload)` i éin transaksjon |

Stor styrke: éit «create_course_tree»-kall kan ta heile kursstrukturen
(seksjonar, modular, quizar, spørsmål, innskriving) som éin nøsta JSON
og bygge alt atomisk. Då kan klienten – uansett kvar han køyrer – byggje
eit fullt kurs frå éitt POST-kall.

### Kva det *ikkje* løyser

- **Infrastruktur utanfor Moodle.** Plugin endrar ikkje bitnami-bilete,
  exe.dev sin e-post-gateway, eller VM-tilgangsstyring.
- **Versjonskobling.** Moodle sine interne API-ar endrar seg mellom
  major-versjonar. Spørsmålsbanken vart skriven om i 4.0; klassar i
  `lib/questionlib.php` har endra seg fleire gonger. Eit plugin som
  fungerer i 4.3 kan brekke i 4.5. Du må vedlikehalde.
- **Distribusjons-kostnad.** Kvar Moodle-instans må installere
  pluginet og køyre `admin/cli/upgrade.php`. Trivielt om du eig
  serveren, krunglete om integrasjonen skal mot fleire Moodle-instansar
  du ikkje styrer (t.d. fylkeskommunale Moodle-installasjonar).
- **Capability-systemet er framleis der.** Brukaren bak tokenet må ha
  rette capabilities. Plugin gjev ikkje admin-rettar gratis.
- **Portabilitet.** Plugin er Moodle-spesifikt. Vil du flytte innhald
  til Canvas, Blackboard eller Brightspace, har du framleis ikkje noko
  felles format.
- **Ytinga.** Plugin sparar HTTP-roundtrips, ikkje database-tid. Det
  «millisekund»-løftet er retorisk – den underliggjande PHP-koden er
  like rask/treg som før.

### Når lønnar det seg

| Bør investere | Bør ikkje investere |
|---|---|
| Same operasjon mange gonger (kursmaler, batch-import) | Éingongs-MVP der du sit på serveren |
| Ekstern orkestrator (CI, anna system, fagsystem) | Lokal scripting du uansett må vedlikehalde |
| Domeneregler skal håndhevast (Statped-konvensjonar) | Operasjonar som er like enkle som eit SQL-kall |
| Atomisitet er viktig (ingen halve kurs) | Sporadisk ad-hoc-redigering |
| Sikkerheits-/audit-krav på integrasjonen | Prototyping og utforskning |

## Andre alternativ vi diskuterte

### Moosh (Moodle Shell)

Eit CLI for Moodle som snakkar med Moodle gjennom interne PHP-API-ar.
Krev ingen Web Service-oppsett eller token. Brukar `course-create`,
`user-create`, `activity-add`, `course-backup`, etc.

- **Eignar seg for:** lokal operativ scripting; CI-jobbar som har SSH
  inn til Moodle-verten.
- **Avgrensingar:** krev filsystem-tilgang. Inga REST-eksponering.
  Krev installasjon i containeren / på verten.
- **For oss:** kunne erstatta både PHP-CLI-skriptet for quiz og SQL-
  snarvegane for seksjonar/enrol. Kjapp veg viss vi vil bli kvitt
  hand-skrivne SQL-snuttar utan å byggje plugin.

### IMS Common Cartridge (`.imscc`)

Standard pakkeformat frå IMS Global. Heile kursstrukturen – seksjonar,
ressursar, oppgåver, vurderingar (QTI), LTI-lenkjer – pakka i éin zip
med `imsmanifest.xml`. Importerast i Moodle, Canvas, Blackboard,
Brightspace m.fl.

- **Eignar seg for:** kursinnhald som skal vere portabelt; arkivering;
  deling mellom etatar / institusjonar.
- **Avgrensingar:** ingen tett runtime-tracking. CC-import-pluginet
  må vere aktivert i Moodle. Byggjeprosessen er ikkje-triviell (XML-
  namespaces, MIME-typar, QTI for quizar).
- **For oss:** den «riktige» løysinga viss kursinnhaldet skal kunne
  re-importerast i andre Statped-system eller delast med fylkeskommunar.
  Kombinerer godt med plugin: plugin for *administrasjon*, CC for
  *innhald*.

### SCORM 1.2 / 2004

Pakkeformat med innebygd JavaScript-runtime som kommuniserer med LMS-et
om progresjon, score, status og bookmarks.

- **Eignar seg for:** moduler der ein vil rapportere kor langt brukaren
  har kome og kva han har svart; sertifiserande opplæring.
- **Avgrensingar:** overkill for reint informativt innhald. Krev
  JavaScript-runtime i pakken.
- **For oss:** ikkje aktuelt for ASK-introen, men relevant om Statped
  vil tilby kurs som rapporterer fullføring til andre system.

### Moodle Backup (`.mbz`)

Moodle sitt eige zip-format frå `Course → Backup`. Enklare enn CC,
inneheld *alt* (sub-modular, blokker, kalenderoppføringar, plugins).

- **Eignar seg for:** kursmaler du genererer éin gong og gjenopprettar
  mange gonger; full migration mellom Moodle-instansar.
- **Avgrensingar:** kun Moodle. Versjonsspesifikt.
- **For oss:** ein god mellomstasjon før plugin. Vi kunne bygd ASK-
  malen éin gong, eksportert som `.mbz`, og henta opp med
  `admin/cli/restore_backup.php` per ny kursvariant.

## Hybrid: pragmatisk tilråding

For eit produksjonssett-opp tippar fordelinga slik:

1. **Innhalds-bygging:** genererer Common Cartridge frå Python (eller
   eit anna verktøy) ut frå fagstoff / CSV. Dette gjev portabilitet og
   versjonerbart innhalds-artefakt.
2. **Moodle-spesifikk administrasjon:** eit local plugin med ein
   håndfull custom REST-endepunkt for ting som ikkje kan stå i CC
   (Statped-spesifikke kategoriar, kohortar, capability-justering,
   atomisk kursoppretting).
3. **Klient:** ein Python-orkestrator som kallar plugin-endpoint for å
   opprette kursskall, så `core_course_import_course_via_rest` (eller
   eit plugin-endpoint) for å laste CC-innhaldet inn i skallet.

Då slepp ein SQL i produksjon, sleng-har ein portabelt innhald, og
held seg vekk frå REST-core sine hol.

## Konkret veg vidare for denne MVP-en

Viss prosjektet skal vekse frå MVP til ein løysing fleire kan bruke:

1. **Bygg `local_statped_ask`-plugin** med tre endepunkt:
   `create_course_tree`, `set_section_content`, `confirm_user`. Plasser
   PHP-skriptet vårt (`create_quiz.php`) inn som ein klasse, eksponert
   over REST.
2. **Erstatt SQL i `enhance_sections.py` og `create_ask_course.py`** med
   kall til plugin-endpoint. Då er heile flyten REST + token.
3. **Bygg ein Common Cartridge-eksportør** for ASK-malen. Då har du eit
   versjonerbart artefakt som kan re-importerast eller delast.
4. **Vurder distribusjon:** viss pluginet skal installerast på fleire
   Moodle-instansar, pakke det som `.zip` og publiser på eit internt
   GitLab / GitHub Enterprise, så det er installerbart via Moodle si
   plugin-administrasjonsside.

Inntil noko av dette er prioritert, er det det vi har i dag —
PHP-CLI + SQL + REST-core — eit fullt akseptabelt MVP-nivå.
