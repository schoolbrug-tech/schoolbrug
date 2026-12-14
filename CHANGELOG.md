# Wijzigingen / Changelog

## v0.176 — 2026-12-14

- Includes all v0.175 functionality. Group sorting migration preserves existing group identities and school records. Reviewed pupil moves retain guardians, results, documents, photos and health arrangements; sealed years remain read-only.
- Updated Dutch/English README and group-management guides, desktop/mobile screenshots and test status. Pilot status remains unchanged.


- Natuurlijke groepsvolgorde (1, 1A, 1B, 2, 10), gedeeld door menu's en keuzelijsten, met beheerdersrangen. / Natural group order across navigation and selectors, with administrator ranking overrides.
- Groepsnamen en leraarkoppelingen corrigeren; leerlingindelingen herstellen via een gecontroleerd voorbeeld, zonder ouderkoppelingen of dossiers te verliezen. / Edit group names/staff and review pupil-placement corrections while retaining guardian links and records.
- Donkere hoverkleuren behouden contrast; meer afstand tussen Inloggen en Wachtwoord vergeten. / Dark hover colors retain contrast; increased spacing between sign-in and password recovery.

- Lichte aanmeldpagina en lichte standaardweergave; donker alleen bij een bewuste accountkeuze, zonder automatische overname van de apparaatstand. / Light sign-in page and default; dark mode requires an explicit account choice.
- Toegankelijk oogicoon binnen het wachtwoordveld, ook op mobiel. / Accessible show/hide eye inside password fields, including mobile layouts.
- Extra uitlogknop onder Instellingen in het linkermenu, naast de bestaande uitlogopties. / Additional sidebar sign-out button below Settings, retaining existing sign-out options.

## v0.175 — 2026-12-13

- Includes the private health module from v0.16 and the expanded portal, explicit year archive, group library, multi-group activities and preferences from v0.17.
- Mark all accessible conversations read without confirming receipts; optional personal unread push summaries, disabled by default.
- Bounded authorized ZIP attachment exports; announcement thank-yous, collapsible long posts and compact date-separated conversations.
- Private own-account photos, show/hide passwords and optional session inactivity PIN with password recovery and rate limiting.
- Optional Google/Microsoft OIDC code flow with PKCE, verified pre-bound subjects and existing school email-code enforcement. Real provider acceptance remains school-specific.
- In-app help/release highlights, school-only feedback and reviewed closure/deletion requests without automatic shared-record erasure.
- Updated Dutch/English documentation and fictional desktop/mobile screenshots. Pilot status remains; independent security review and physical mobile/provider acceptance are still required.


## v0.17 — uitgebreid portaal / expanded portal

- Emergency contacts and scoped child navigation; ordinary change handling remains separate from health.
- Explicit shared child conversations, message filters, authorized group media library and versioned announcement corrections.
- Category/group push preferences, week/day calendar, multi-group activities with attendance and volunteer requests.
- Light/dark/system/contrast themes, keyboard focus and reduced motion.
- Explicit school-year enrollment snapshots, read-only conversation archives and revocable original-participant grants.
- Low-priority work reserved for v0.175.


## v0.16 — gezondheid en afspraken / health information

- Private per-child allergy, health and medication arrangements, with separate view/submit/review permissions.
- Pending submissions remain visible without silently replacing current arrangements; optimistic version checks and serialized review prevent lost updates.
- Source and decisions, access audit, policy-driven history cleanup, existing-data migration and no medical content in ordinary push or class lists.
- Medication times are arrangements only; no dose calculations, administration log or alarm service.
- Includes previously prepared profile/contact corrections. Normal work reserved for v0.17; low priority for v0.175.


## v0.15 — 2026-12-12

- Installer/updater kiest de nieuwste gepubliceerde genummerde release (inclusief pilots), slaat actuele gezonde installaties over en bewaart configuratie en schoolgegevens. / Installer/updater selects the latest published numbered release (including pilots), skips healthy current deployments and retains configuration and school data.
- Back-up vóór codewijzigingen en migraties, alleen veilige Git-fast-forwards, geen reset/downgrade of overschrijven van eigen code; status pas na gezonde start. / Backup before code/migration changes, fast-forward Git updates only, no resets/downgrades or overwriting local edits; deployment state is saved after healthy startup.
- Ontbrekende hulpmiddelen optioneel via pakketbeheer; bestaande geschikte hulpmiddelen blijven behouden. / Optional missing-tool installation through native package managers; suitable existing tools are retained.
- Volledige v0.10→v0.15-proef met fictieve leerling, ouderkoppeling en privé-PDF; back-up hersteld; tweede run slaat installatie over. / Full v0.10→v0.15 exercise preserving a fictional pupil, guardian link and private PDF; backup restored; a second run skips deployment.


- Kinddossier per leerling met resultaten, documenten en foto's; gecontroleerde invoer per klas. / Per-child records with results, documents/photos and reviewed class entry.
- Nieuwe expliciete lerarenrechten; actuele controle op kind-/groep-/schooltoegang bij iedere download. / Separate opt-in teacher capabilities and current child/group/school checks on every download.
- Resultaten corrigeren, onderdelen intrekken/herstellen; PDF/JPEG/PNG tot 10 MB. / Correct results and withdraw/restore visibility; PDF/JPEG/PNG up to 10 MB.
- Platformonafhankelijke Python-installatiehulp voor Git + Docker Compose, zonder bestaande configuratie te overschrijven. / Cross-platform Python helper for Git + Docker Compose that preserves existing configuration.
- Installatielink alleen bij lege, vrijgegeven installatie; tussenruimte en beheerknoppen verbeterd. / Setup link only on an empty authorised installation; improved dashboard spacing and buttons.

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
