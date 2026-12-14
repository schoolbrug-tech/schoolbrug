# SchoolBrug v0.176

**Nederlands** · [English](README.en.md)

**Open source communicatie tussen school en thuis, op de eigen server van de school.**

[Installatie en uitleg](https://schoolbrug-tech.github.io/schoolbrug/) · [Releases](https://github.com/schoolbrug-tech/schoolbrug/releases) · [Testbevinding melden](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=test_report.md) · [Bijdragen](CONTRIBUTING.md)

SchoolBrug brengt de berichtenbus, schoolagenda en informatie over je kind samen. Leraren delen nieuws en activiteiten. Ouders lezen, reageren, melden hun kind afwezig en boeken een oudergesprek. Dat kan op een laptop, tablet of telefoon.

De school beheert accounts, groepen, ouder-kindkoppelingen en gegevens zelf. Er is geen verplichte externe schooladministratie, betaalprovider of centrale SchoolBrug-cloud. De software is **AGPL-3.0-only**, zonder SchoolBrug-abonnement of softwarelicentiekosten. Hosting, stroom, opslag, e-mail en onderhoud kunnen wel geld of tijd kosten.

**Status: v0.176 is een pilotrelease.** Begin met fictieve gegevens en een kleine testgroep. De toepassing is nog niet onafhankelijk op veiligheid beoordeeld of voor brede productie-uitrol goedgekeurd.

## Installeren en bijwerken

Met Git en Python 3.10+ beschikbaar:

```bash
git clone https://github.com/schoolbrug-tech/schoolbrug.git
cd schoolbrug
python3 install.py --install-tools
```

Op Windows: gebruik `py install.py --install-tools`. De hulp kan ontbrekende Git/Docker-hulpmiddelen via WinGet, Homebrew of ondersteunde Debian/Ubuntu-pakketten installeren. Bestaande geschikte hulpmiddelen worden niet opnieuw geïnstalleerd. Pakketbeheer, beheerdersrechten, Docker Desktop/virtualisatie en eventuele OS-bevestigingen moeten beschikbaar zijn; het script installeert Python niet.

Voor een bestaande Git-installatie voer je in dezelfde map opnieuw `python3 install.py` uit. De hulp kiest de nieuwste gepubliceerde genummerde SchoolBrug-release, **inclusief pilotreleases**, maakt vóór een wijziging een back-up en voert code-update en migraties uit. Een al actuele, gezonde installatie wordt overgeslagen. Eigen codewijzigingen en een onveilige downgrade worden niet overschreven. `.env`, accounts, database en privébestanden blijven behouden. De standaard back-upmap staat naast de broncodemap; bewaar ook een kopie buiten de server.

Alleen controleren: `python3 install.py --check`. Een gecontroleerd ZIP-bestand of lokale ontwikkelversie starten: `python3 install.py --local`. Containerimages binnen de ingestelde versies bewust vernieuwen: `python3 install.py --refresh-images`. De app gebruikt vastgelegde afhankelijkheden; het script werkt niet het hele besturingssysteem bij.

DNS, domein/HTTPS, SMTP, push en externe back-ups blijven afzonderlijk in te richten. Zie [snelle Git-installatie en updates](docs/nl/git-installatie.md) en de [volledige handleiding](docs/nl/installatie.md).

## Resultaten en kinddossiers

Een eigen dossier per kind bevat resultaten (cijfers of beschrijvingen), documenten en foto's. Leraren kunnen één resultaat toevoegen of na een controlevoorbeeld de resultaten van een klas invoeren. Ouders zien uitsluitend hun gekoppelde kind. De nieuwe dossierrechten staan standaard uit voor leraren; de beheerder schakelt ze per medewerker en eigen groepen in. Uploads: PDF/JPEG/PNG, maximaal 10 MB per bestand. Zie [Kinddossier](docs/nl/kinddossier.md).

## Zo ziet het eruit

Groepsbeheer voor de schoolbeheerder op een computer:

![SchoolBrug groepsbeheer met natuurlijke groepsvolgorde, bewerken en leerlingindeling](docs/assets/screenshots/desktop.jpg)

Het kindportaal voor ouders op een mobiele schermbreedte:

<img src="docs/assets/screenshots/mobile.jpg" alt="Mobiele SchoolBrug-interface met school, klas, kind en navigatie" width="300">

Dit zijn screenshots van de werkende v0.176-webinterface met uitsluitend fictieve gegevens. De mobiele afbeelding is een browserweergave op 390 × 844; het is geen native app en geen bewijs van pushbezorging op een telefoon.

## Wat kun je ermee?

| Voor school en leraren | Voor ouders en verzorgers |
| --- | --- |
| Nieuws delen met de hele school, een klas of een ouder | Nieuws lezen en persoonlijk contact met school |
| Foto's, video's en PDF's delen | Bijlagen bekijken en downloaden |
| Urgente ontvangstbevestigingen en gerichte herinneringen | Zelf bevestigen dat een belangrijk bericht is ontvangen |
| Polls/formulieren met sluitmoment, resultaten en CSV-export | Antwoorden invullen en vóór het sluitmoment wijzigen |
| Agenda, activiteiten en vrijwilligersvragen beheren | Kalender in lijst- of maandweergave en een persoonlijke iCal-link |
| Beschikbaarheid over meerdere weken voor oudergesprekken | Een beschikbaar tijdvak boeken of annuleren |
| Absenties bekijken en verwerken | Absentie, doorlopende ziekte en herstel melden |
| Leerlingen en ouderkoppelingen via Excel/CSV importeren | Alleen toegang tot de gekoppelde kinderen |
| Leraren koppelen aan groepen en functies afzonderlijk toestaan | Vrijwillige klasouderchat per schooljaar, zonder leraar |
| Eigen schoollogo, openingstijden en contactgegevens invullen | Schoolinformatie centraal terugvinden |

Ongelezen berichten en nieuwe agenda-items hebben tellers. Gesprekken kunnen worden gearchiveerd of gedempt. Browserpush ondersteunt stiltemodus en een testmelding naar het eigen apparaat. Toegang tot bestanden en leerlingprofielen wordt op school, groep en ouder-kindkoppeling gecontroleerd.

## School inrichten na installatie

De installatiehulp toont de eenmalige sleutel. Bij een handmatige installatie laat de ICT-beheerder na het starten van de server één keer uitvoeren:

```bash
docker compose exec web python manage.py begin_setup
```

Open `https://<eigen-schooladres>/accounts/setup/` en vul de eenmalige sleutel in. Maak de school en beheerder aan met een **e-mailadres en zelfgekozen wachtwoord**. Een willekeurige bezoeker kan de installatie zonder sleutel niet claimen. De sleutel verloopt na 24 uur en wordt na gebruik ongeldig.

Na aanmelden begeleidt **School inrichten** je door:

1. Schoolgegevens, logo en openingstijden.
2. Schooljaar en groepen.
3. Leraren, hun groepen en de rechten per functie.
4. Leerlingen en ouders importeren, met een controlevoorbeeld.
5. Persoonlijke activatiemails: iedereen kiest zelf een wachtwoord.
6. Optionele extra e-mailcode bij inloggen, pas ingeschakeld nadat de beheerder een ontvangen controlecode invoert.

Bestaande beheerders gebruiken dezelfde inrichting via Instellingen → **School inrichten en beheren**. Er worden bij een normale installatie geen demoaccounts aangemaakt. Het eerste beheerdersaccount is de vertrouwde technische instantiebeheerder; leraren krijgen die rechten niet.

Verder zijn onder andere verlopen boekingen geblokkeerd, tijdvakken per week gefilterd, schoolbrede berichten voor medewerkers zichtbaar gemaakt, beheerrechten op eigen-schoolformulieren verbeterd en bijlagen herkenbaar gemaakt. Zie [wijzigingen](CHANGELOG.md).

## Installeren: eenvoudig of technisch

| Uitleg | Nederlands | English |
| --- | --- | --- |
| Wat is SchoolBrug, in gewone taal? | [Eenvoudige uitleg](docs/nl/uitleg.md) | [Overview](docs/en/overview.md) |
| Starten met hulp van school-ICT | [Snelstart](docs/nl/snelstart.md) | [Quick start](docs/en/quickstart.md) |
| Server, domein, SMTP, updates en herstel | [Volledige installatie](docs/nl/installatie.md) | [Full installation](docs/en/installation.md) |
| Hoe de software is opgebouwd | [Technische uitleg](docs/nl/techniek.md) | [Architecture](docs/en/architecture.md) |

De standaardopstelling gebruikt Docker Compose, PostgreSQL, Django/Gunicorn en Caddy met HTTPS. Gebruik een eigen subdomein, bijvoorbeeld `ouders.school.example`. Een directe installatie onder `/schoolbrug/` op een bestaande website is nog niet ondersteund; een link of doorverwijzing kan wel. GitHub Pages host alleen deze openbare uitleg.

Een ICT-beheerder moet bereikbaarheid van buiten de school, e-mail, updates en herstelbare back-ups regelen. Een pc die slaapt of alleen op school-wifi bereikbaar is, is onvoldoende voor ouders thuis. Configureer echte SMTP voor activatie, wachtwoordherstel en inlogcodes. Gebruik PostgreSQL voor gelijktijdig schoolgebruik; SQLite is voor lokale demonstratie.

## Op de telefoon

SchoolBrug is een **PWA**: een website die je als icoon op het beginscherm kunt zetten. Ouders openen het schooladres met `/installeren/` erachter en krijgen uitleg voor hun toestel. Android kan een installatieknop aanbieden; op iPhone gebeurt toevoegen via Safari → Deel → Zet op beginscherm. De gebruiker bevestigt de installatie zelf.

Er zijn nog geen native iOS-/Android-apps. Push vraagt HTTPS, ingestelde pushsleutels, een draaiende pushworker en toestemming op het toestel. Controleer fysieke ontvangst met **Instellingen → Testmelding sturen**, ook met de PWA gesloten. SchoolBrug zet privéberichten en leerlinggegevens niet in een offline cache.

## Help mee: school-ICT en ouders gezocht

**Ben je ICT-beheerder op een school, leraar, ouder met programmeerervaring of iemand die goed ziet waar bediening eenvoudiger kan? Test mee en help SchoolBrug verder ontwikkelen. Ook zonder programmeerervaring kun je bijdragen.**

- **Ouders en leraren:** test aanmelden, berichten, agenda en afspraken op echte telefoons en laptops. Beschrijf waar je vastloopt.
- **ICT-beheerders:** probeer een schone installatie, upgrade, SMTP, push en een echte back-up/herstelproef.
- **Ontwikkelaars:** lever kleine, controleerbare verbeteringen aan functies, beveiliging, toegankelijkheid, tests of uitleg.
- **Iedereen:** help de Nederlandse en Engelse uitleg begrijpelijk en actueel houden.

[Meld een testbevinding](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=test_report.md) · [Stel een verbetering voor](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=feature_request.md) · [Lees hoe je bijdraagt](CONTRIBUTING.md)

Gebruik verzonnen gegevens. Plaats geen echte leerlinggegevens, privégesprekken, tokens, activatielinks of wachtwoorden in openbare meldingen. Beveiligingsproblemen gaan via de [privéroute](https://github.com/schoolbrug-tech/schoolbrug/security/advisories/new).

## Ontwikkelen en testen

Lokale demonstratie met PowerShell en Python 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
$env:DJANGO_DEBUG='1'
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py seed_fase2
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Demoaccounts zoals `beheerder / Welkom123` zijn uitsluitend voor lokale fictieve tests. Gebruik ze niet op een schoolserver en stel deze ontwikkelserver niet publiek beschikbaar.

```powershell
.\.venv\Scripts\python.exe manage.py test --settings=config.test_settings
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

De v0.176-controles omvatten regressietests op PostgreSQL en SQLite, de Git-updater op Windows, echte HTTP-formulieren, versie-upgrades en browserweergaven op desktop- en telefoonbreedte. De exacte resultaten staan in de [teststatus](KWALITEIT-EN-TESTSTATUS.md). Echte Google/Microsoft-aanmelding vereist nog een acceptatietest met de schoolregistratie; fysieke pushontvangst, echte SMTP-aflevering en volledige toegankelijkheid zijn niet hiermee bewezen. Zie ook het [mobiele testplan](TESTPLAN-MOBIEL.md).

## Wat staat nog open?

Een compleet toestemmingsregister per gebruiksdoel, automatische schooljaarovergang, volledig uitgewerkte bewaarbeleid-/verwijderprocessen, sterkere beheer-MFA en onafhankelijke beveiligingsreview. Het expliciete leesarchief en de aanvraagroute voor accountsluiting zijn beschikbaar; zij vervangen die bredere processen niet. Google/Microsoft-aanmelding is optioneel toegevoegd en vereist eigen schoolconfiguratie en praktijkacceptatie. E-mailcodes zijn geen phishingbestendige MFA. Sms-login, automatische vertaling en native apps zijn niet gebouwd. Betalingen vallen buiten de communicatiebasis.

Zie [productstatus](PRODUCTSTATUS.md). De projectcode is AGPL-3.0-only; afhankelijkheden behouden hun eigen licenties. Zie [LICENSE](LICENSE), [DEPENDENCIES.md](DEPENDENCIES.md) en [SECURITY.md](SECURITY.md). De broncodedownload in de app bevat geen lokale configuratie, database, uploads of Git-geschiedenis.
