# Wijzigingen / Changelog

## v0.10 — 2026-12-12

### Nederlands

- Begeleide eerste installatie met servergegenereerde, gehashte, tijdelijke eenmalige sleutel. Bestaande installaties kunnen niet worden heropend.
- Beheerder met e-mailadres en wachtwoord; inrichting van schoolgegevens, schooljaar, groepen, leraren en afzonderlijke functie-/groepsrechten.
- Persoonlijke activatiemails voor leraren en geïmporteerde ouders. Ontvangstcontrole vóór verplichte extra e-mailcodes.
- Verstreken/gestarte oudergesprekken niet boekbaar; tijdvakken per week en bezetting zonder query per tijdvak.
- Schoolbrede mededelingen ook voor actieve medewerkers. Eigen-schoolformulieren/resultaten/export voor beheerders, zonder algemene inzage in privégesprekken.
- Publicatiebevestiging, aankruisvakjes voor deelnemers, herkenbare bijlagnamen/type/grootte, CSV-bestandsnamen met titel/datum en lokale tijden.
- Oude leerlingprofielfoto verwijderen na geslaagde commit; queryverbeteringen met behoud van actuele ouder-kindrechten; ongebruikte vertaalvoorkeur verborgen.
- Pushzelftest voor het huidige eigen apparaat; grotere mobiele bediening en leesbaardere tekst. Dit vervangt geen fysieke toesteltest.
- Eén back-upimplementatie met archiefcontrole en SHA-256-controlesommen; SMTP-TLS instelbaar via Compose.
- Nederlandse en Engelse README en installatie-uitleg bijgewerkt, met twee screenshots van echte webpagina's met fictieve gegevens.

Getest: 201 PostgreSQL-tests geslaagd; SQLite 197 geslaagd en vier overgeslagen; eerste installatie via echte HTTP-formulieren. Pilotrelease: echte SMTP/push, privacyprocessen, compleet toestemmingsregister, volledige schooljaarovergang, sterke beheer-MFA en onafhankelijke beveiligingsreview blijven nodig.

### English

- Server-authorised initial setup using a hashed, expiring, single-use key. Existing installations cannot be reclaimed.
- Email/password administrator creation and guided school details, school year, groups, teacher capabilities and assignments.
- Private activation emails for staff and imported parents. Verification of a received code before requiring additional email login challenges.
- Reject expired/started appointment slots; filter by week and calculate occupancy without per-slot queries.
- Include active staff in school-wide announcements. Allow administrators to manage their own school's forms/results/exports without general access to private conversations.
- Publication feedback, checkbox participant selection, recognisable attachment names/type/size and dated, locally formatted CSV exports.
- Remove replaced pupil profile photos after commit; bounded recipient queries retain current guardian-link checks; hide unused translation preference.
- Push self-test for the current user's device; larger mobile controls and more readable text. Physical device acceptance remains necessary.
- Unified backup entry point with archive inspection and SHA-256 checksums; configurable SMTP TLS in Compose.
- Rewritten Dutch/English README and setup guides, with two screenshots from real pages using fictional data.

Validation: 201 PostgreSQL tests passed; SQLite passed 197 and skipped four. Initial setup exercised through real HTTP forms. Pilot release: real SMTP/push, privacy processes, full consent records, year rollover, strong administrator MFA and independent security review remain release work.
