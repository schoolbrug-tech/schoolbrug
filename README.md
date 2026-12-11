# SchoolBrug

**Nederlands** · [English](README.en.md)

[Broncode](https://github.com/schoolbrug-tech/schoolbrug) · [Installatie / documentation](https://schoolbrug-tech.github.io/schoolbrug/)

Zelfstandig te hosten oudercommunicatie voor scholen, onder AGPL-3.0-only. De school beheert leerlingen, groepen, ouderkoppelingen, medewerkers en gegevens zelf. De communicatiebasis vereist geen externe schooladministratie of betaalprovider.

## In gewone taal

SchoolBrug is een digitale schoolmap, agenda en berichtenbus bij elkaar. De school zet het op een eigen beheerde computer of server. Leraren delen nieuws en ouders lezen of reageren vanaf hun telefoon, tablet of laptop. Ouders krijgen een eigen account via school; ze hoeven geen software op een server te installeren.

De school regelt een ICT-beheerder voor de installatie, updates en back-ups. Er zijn geen SchoolBrug-softwarelicentiekosten; stroom, opslag en beheer kunnen wel tijd of geld kosten. Het project is nog een pilot.

**Kies je uitleg:** [Gewone taal](docs/nl/uitleg.md) · [Technische uitleg](docs/nl/techniek.md) · [Snelstart met ICT](docs/nl/snelstart.md) · [Uitgebreide installatie](docs/nl/installatie.md)

## Help mee: school-ICT en ouders gezocht

**Ben je ICT-beheerder op een school, leraar, of ouder met interesse in techniek? Test SchoolBrug en help mee verbeteren en verder ontwikkelen. Ook zonder programmeerervaring kun je bijdragen.**

- **Ouders en leraren:** probeer de mobiele bediening, berichten, agenda en afspraken. Vertel wat onduidelijk is of niet werkt.
- **ICT-beheerders:** test installatie, veilig bereikbare hosting, updates, back-up/herstel en meldingen.
- **Ontwikkelaars:** verbeter code, toegankelijkheid, beveiliging en documentatie met kleine, controleerbare pull requests.
- **Iedereen:** help de uitleg begrijpelijk te maken en vertalingen van documentatie bij te houden.

[Meld een testbevinding](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=test_report.md) · [Stel een verbetering voor](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=feature_request.md) · [Zo kun je bijdragen](CONTRIBUTING.md)

Test eerst met verzonnen gegevens. Zet geen leerlinggegevens, privégesprekken of geheimen in openbare meldingen. Beveiligingsproblemen meld je via de [privéroute](https://github.com/schoolbrug-tech/schoolbrug/security/advisories/new).

## Wat werkt

- Schoolbrede en groepsmededelingen, nieuwsbrieven, persoonlijke berichten en groepsgesprekken.
- Foto-, video- en documentbijlagen; gecontroleerde downloads, fotoweergave en videoafspelen binnen gesprekken.
- Ongelezentellers, leesstatus voor medewerkers, archiveren, meldingen dempen en reacties pauzeren/gesprekken afsluiten.
- Absenties door ouders en medewerkers, doorlopende ziekmeldingen, beter melden, privacyvoorkeuren en contactgegevens.
- Activiteiten, vrijwilligersvragen, gespreksboekingen en annuleringen met capaciteitscontrole.
- Persoonlijke agenda met activiteiten en eigen gesprekken; intrekbare iCal-link en handmatige ICS-import met controle vooraf.
- Ouderchat per ingericht schooljaar (uit / alleen ouders, zonder leerkrachten), per-functierechten voor medewerkers, afgeschermde leerlingprofielen en optionele foto.
- Excel/CSV-import van leerlingen, groepen en ouderkoppelingen, met voorbeeld, controle en expliciete bevestiging.
- Webpush met dagelijkse stiltemodus; vertalen staat voorlopig uit.
- Beschikbaarheid over meerdere ISO-weken met automatische gespreksindeling, controle vooraf en overlapbewaking.
- Gecontroleerde ouderregistratie/kindkoppeling, aanmelden met unieke e-mail of gebruikersnaam en optionele extra e-mailcode.
- Databasegestuurde inlogbegrenzing, basis-auditregistratie, Content Security Policy en healthcheck.
- Groepsleerlingen en direct oudercontact; urgente berichten met expliciete bevestiging en gerichte handmatige herinneringen.
- Polls en formulieren met sluitmoment, eigen antwoorden, resultaten en CSV-export.
- Nieuwe lichte GUI met roze accenten, groepskleuren, zijbalk en mobiele ondernavigatie.

Dit is een verbeterde pilotversie. De toepassing is nog niet onafhankelijk op veiligheid beoordeeld of voor brede productie-uitrol goedgekeurd. Zie `KWALITEIT-EN-TESTSTATUS.md` voor tests en resterende verschillen. De oudere `STAP-*`-documenten zijn historische projectnotities.

## Lokale demonstratie (PowerShell, Python 3.12+)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
$env:DJANGO_DEBUG='1'
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py seed_fase2
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Open `http://127.0.0.1:8000/`. Alleen in deze fictieve demo: `beheerder / Welkom123` of `ouder1 / Welkom123`. Een herhaalde seed overschrijft bestaande wachtwoorden niet. Gebruik geen echte leerlinggegevens in een demo met deze accounts.

## Installatiehandleidingen / Installation guides

| Taal / language | Eenvoudig / simplified | Uitgebreid / full |
| --- | --- | --- |
| Nederlands | [Snelstart](docs/nl/snelstart.md) | [Installatie en beheer](docs/nl/installatie.md) |
| English | [Quick start](docs/en/quickstart.md) | [Installation and administration](docs/en/installation.md) |

[Documentatiestartpagina](docs/index.md) · [Publiceren op GitHub Pages](docs/github-pages.md)

## Zelfhosting

De standaardopstelling gebruikt een eigen subdomein van de school. Een direct subpad zoals `/schoolbrug/` is nog niet ondersteund; de schoolwebsite kan wel daarnaar linken of doorverwijzen. GitHub Pages is alleen voor de openbare documentatie, niet voor de schoolapp/database.

Volg `INSTALLATIEHANDLEIDING.md`. Productie gebruikt PostgreSQL, Gunicorn, WhiteNoise en Caddy met HTTPS. Er worden geen demoaccounts aangemaakt. Geheime instellingen staan in een eigen `.env`; database en privébijlagen staan in blijvende Docker-volumes. Begin met een beperkte pilot en controleer back-up/herstel en bereikbaarheid van buiten de school.

## Tests

```powershell
$env:DJANGO_DEBUG='1'
.\.venv\Scripts\python.exe manage.py test
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

De vier gelijktijdigheidstests draaien alleen op PostgreSQL; SQLite is geschikt voor lokale demonstraties. Voor HTTP-testclients met productievariabelen bestaat `config.test_settings`.

## Open source

De projectcode wordt aangeboden onder AGPL-3.0-only; zie `LICENSE`. Via de voettekst kan de geïnstalleerde broncode worden gedownload, zonder `.env`, databases, uploads of Git-historie. Afhankelijkheden hebben hun eigen licenties. Er zijn geen SchoolBrug-softwarelicentiekosten; elektriciteit, internet, opslag, back-ups, domeinnaam en beheer kunnen wel kosten geven.

## Zelfstandig en verder testen

SchoolBrug beheert de schoolomgeving zelfstandig. Gegevens en absenties blijven in de eigen installatie. Externe administratieconnectors en betalingen behoren niet tot de communicatiebasis. Microsoft-/Google-login is optioneel toekomstig gemak, geen basisvereiste.

De communicatiebasis is nog niet productiegereed verklaard. Zie `PRODUCTSTATUS.md` voor de concreet ontbrekende functies en `TESTPLAN-MOBIEL.md` voor de lokale, iPhone- en Android-acceptatie. Geslaagde automatische GitHub-tests zijn geen bewijs dat fysieke toestellen al zijn getest. Publiceer nooit schooldata, .env, activatielinks, inlogcodes of privéuploads in de repo.
