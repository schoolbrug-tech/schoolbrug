---
layout: default
home: ../index.html
title: Installatie en beheer — Nederlands
lang: nl
---
# SchoolBrug: installatie en eerste beheer

[Documentatie](../index.md) · [Eenvoudige versie](snelstart.md) · [English](../en/installation.md)

Voor de ICT-beheerder. Gecontroleerd tegen de broncode op **12 december 2026**. Dit document beschrijft de standaard `docker-compose.yml`, niet de aangepaste lokale PWA-test met poorten 8080/8443 en een tijdelijke certificaatautoriteit. Een nieuwe installatie bij een echte school is hiermee nog niet uitgevoerd of goedgekeurd.

## Korte route in v0.15

Met Git en Python 3.10+ beschikbaar: clone de repository en voer `python3 install.py --install-tools` uit (Windows: `py install.py --install-tools`). Voer voor latere updates `python3 install.py` opnieuw uit in dezelfde map. Actuele gezonde installaties worden overgeslagen; een wijziging krijgt eerst een back-up. Zie [Git-installatie en updates](git-installatie.md) voor de werking, opties en OS-voorwaarden. De onderstaande handmatige route blijft beschikbaar. Voor een uitgepakte release-ZIP gebruik je bewust `python3 install.py --local`.

## 1. Wat je installeert

| Onderdeel | Taak | Publiek bereikbaar? |
| --- | --- | --- |
| Caddy (`proxy`) | HTTPS, certificaten en doorsturen naar de app | TCP 80/443 |
| Django/Gunicorn (`web`) | Portaal, API en beveiligde bestandsdownloads | Alleen via Caddy |
| PostgreSQL (`db`) | Accounts, leerlingen, gesprekken en instellingen | Nee |
| Pushworker (`push-worker`) | Optionele aflevering van browsermeldingen | Geen inkomende poort |

Database, uploads en Caddy-certificaten blijven in Docker-volumes bewaard bij opnieuw maken van containers. De communicatiebasis vereist geen externe schooladministratie. Betalingen zijn buiten scope. Vertalen is in de huidige applicatie uitgeschakeld; start de aanwezige historische vertaalcontainer niet als onderdeel van deze installatie.

## 2. Server en verantwoordelijkheden

De referentieopstelling is een onderhouden 64-bits Linux-server met Docker Engine en Compose. Installeer Docker volgens de [officiële instructies](https://docs.docker.com/engine/install/ubuntu/) voor het gekozen besturingssysteem. Installeer ook Python 3 op de computer die het back-upscript uitvoert.

Controleer:

- Server blijft aan en slaapt niet; netwerk en tijdsynchronisatie zijn betrouwbaar.
- Docker start na een herstart en de containers komen terug. `restart: unless-stopped` herstart geen handmatig gestopte container.
- Voldoende RAM, CPU en schijfruimte zijn beschikbaar. Er is nog geen bewezen minimum of capaciteit per schoolgrootte; meet tijdens een beperkte pilot. Video’s bepalen veel van de opslagbehoefte.
- Een beheerder is aangewezen voor updates, toegang, back-ups en incidenten.
- Back-ups staan buiten de server en herstel wordt geoefend.

Windows met Docker Desktop is bruikbaar voor de bestaande testopstelling. Linux-containers/virtualisatie en automatisch opstarten moeten daar goed zijn ingericht. Een gewone school-pc is niet automatisch een betrouwbare 24-uursserver. Docker Desktop kan eigen licentievoorwaarden hebben; SchoolBrug is AGPL-3.0-only.

## 3. Eigen schooldomein en HTTPS

### Aanbevolen: een subdomein

Voorbeeld: `https://ouders.school.example`, naast `https://www.school.example` voor de gewone website. Vervang alle `.example`-adressen in dit document door eigen gegevens.

1. Laat een DNS A-record naar het publieke IPv4-adres van de SchoolBrug-server maken. Gebruik een AAAA-record alleen als IPv6 werkelijk goed is ingericht.
2. Regel met de netwerkbeheerder bereikbaarheid van TCP 80 en 443 naar Caddy. De standaard Compose publiceert uitsluitend die twee poorten.
3. Zorg voor een vast intern serveradres als een router verkeer doorstuurt. Bij CGNAT of geblokkeerde inkomende poorten werkt gewone portforwarding niet; kies met ICT een andere bereikbare server of aangepaste netwerkoplossing.
4. Controleer dat poorten 80/443 op de machine vrij zijn. Draait daar al een webserver/reverse proxy, dan is een aangepaste proxy-/Compose-configuratie nodig. Start niet twee servers op dezelfde poorten.
5. Test buiten school, bijvoorbeeld via mobiele data. Alleen LAN-bereikbaarheid is geen oudertoegang vanaf huis.

Caddy vraagt bij correcte DNS en bereikbaarheid automatisch vertrouwde certificaten aan en vernieuwt deze. Bewaar de Caddy-volumes. Zie [Caddy automatic HTTPS](https://caddyserver.com/docs/automatic-https).

### Een pad achter de bestaande website

`https://www.school.example/schoolbrug/` is **geen ondersteunde directe installatielocatie in deze versie**. Manifest, serviceworker, pushverzoeken en verschillende links gebruiken rootpaden. Alleen een proxy die `/schoolbrug/` wegstript is onvoldoende en kan ook botsen met de serviceworker van de bestaande website.

Een bestaande website mag wel een link of een tijdelijke 302-doorverwijzing van `/schoolbrug/` naar `https://ouders.school.example/` aanbieden. De adresbalk verandert dan naar het subdomein. Laat dit door de websitebeheerder doen; DNS alleen maakt geen pad-doorverwijzing.

Installeer voor normaal oudergebruik geen zelfondertekende certificaten op telefoons. De certificaatprofielen uit onze lokale pc-test zijn uitsluitend tijdelijk testmateriaal. GitHub Pages kan de documentatie tonen, maar geen Django-app of PostgreSQL hosten.

## 4. Broncode en configuratie

Download de broncode uit de [SchoolBrug-repository](https://github.com/schoolbrug-tech/schoolbrug) of haal deze op met Git:

```bash
git clone https://github.com/schoolbrug-tech/schoolbrug.git
cd schoolbrug
```

Gebruik een beoordeelde versie en open de map met `manage.py`, `Dockerfile` en `docker-compose.yml`. v0.15 is een genummerde pilotrelease; nog geen goedkeuring voor brede productie-uitrol.

Deze commando’s gebruiken Linux/Bash en worden vanuit die projectmap uitgevoerd:

```bash
docker version
docker compose version
python3 --version
cp .env.example .env
chmod 600 .env
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

Genereer twee onafhankelijke waarden met het laatste commando. Bewaar ze uitsluitend op de server/in de beveiligde beheeromgeving. Vul `.env` in:

| Variabele | Inhoud |
| --- | --- |
| `SCHOOLBRUG_HOST` | Bijvoorbeeld `ouders.school.example`; alleen de hostnaam, geen scheme/pad/poort |
| `DJANGO_SECRET_KEY` | Eerste willekeurige waarde, minimaal 50 tekens |
| `DB_PASSWORD` | Tweede willekeurige waarde; apart van Django-geheim |
| `EMAIL_HOST` | SMTP-server van de school |
| `EMAIL_PORT` | Standaard `587`, met STARTTLS |
| `EMAIL_HOST_USER` | SMTP-gebruikersnaam, indien nodig |
| `EMAIL_HOST_PASSWORD` | SMTP-wachtwoord, indien nodig |
| `DEFAULT_FROM_EMAIL` | Geldig afzenderadres dat de relay accepteert |
| `WEBPUSH_*` | Later invullen voor browserpush |
| `LIBRETRANSLATE_URL` | Leeg laten; vertalen staat uit |

De standaard Compose stelt productie, PostgreSQL, toegestane hosts en CSRF-origin in. Laat debug uit. Publiceer de interne webpoort 8000 en databasepoort 5432 niet. Proxyheaders worden vertrouwd omdat alleen Caddy de webcontainer hoort te bereiken. Dit is geen vrijbrief om willekeurige proxies/headers te vertrouwen.

Alleen `EMAIL_USE_TLS=0` in `.env` zetten verandert de standaard Compose niet: die variabele wordt daarin niet doorgegeven. De standaard gebruikt STARTTLS. Vereist de mailomgeving een andere transportinstelling, laat ICT de deployment expliciet aanpassen en testen.

Verander `DB_PASSWORD` bij een bestaande database niet alleen in `.env`: het wachtwoord in PostgreSQL moet gecoördineerd worden gewijzigd. Bewaar de bestaande `DJANGO_SECRET_KEY` en VAPID-sleutels bij updates en herstel.

### Windows 11 / PowerShell

Gebruik een ondersteunde Windows-versie met Docker Desktop ingesteld op Linux-containers/WSL 2. Volg de [officiële Windows-installatie-instructies](https://docs.docker.com/desktop/setup/install/windows-install/). Installeer Python 3 en controleer `py --version`. Open PowerShell in de broncodemap.

De `docker compose`-opdrachten in deze handleiding blijven gelijk. Vervang de Linux-bestands- en Python-opdrachten door:

```powershell
Copy-Item .env.example .env
py -c "import secrets; print(secrets.token_urlsafe(64))"
```

Voer het Python-commando twee keer uit. Gebruik Windows-bestandsrechten om `.env` uitsluitend voor de bevoegde beheerder en noodzakelijke back-upvoorziening toegankelijk te maken; `chmod` is geen Windows-instructie. Voor een back-up, met een werkelijk bestaande beveiligde locatie:

```powershell
py deploy/backup.py D:\SchoolBrugBackups
```

Vervang het voorbeeldpad. Houd Docker Desktop actief en slaapstand uit. Controleer expliciet wat er na een Windows-herstart en vóór een gebruikersaanmelding gebeurt; Docker Desktop is niet vanzelf een onbeheerde schoolserver. Deze handleiding verandert geen firewall- of routerregels automatisch. Voor langdurige dienstverlening heeft de Linux-referentieopstelling de voorkeur.

## 5. Starten en gezondheid controleren

```bash
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose logs --tail=100 web proxy
```

De startopdracht voert migraties en `collectstatic` uit. Wacht tot `db` en `web` gezond zijn. De proxy wordt daarna gestart. Deel geen logbestanden met persoonsgegevens of geheimen publiek.

Controleer vanaf een ander netwerk:

```bash
curl --fail https://ouders.school.example/healthz/
```

Verwacht `{"status": "ok"}` en geen certificaatwaarschuwing. Gebruik geen `curl -k` om problemen te verbergen. Controleer ook de aanmeldpagina in een normale browser.

## 6. School en beheerder aanmaken

De ICT-beheerder opent eenmalig de installatie op de server:

```bash
docker compose exec web python manage.py begin_setup
```

Open daarna `https://ouders.school.example/accounts/setup/`. Vul de getoonde installatiesleutel, schoolnaam, naam van de beheerder, e-mailadres en een eigen sterk wachtwoord in. De sleutel is 24 uur geldig, wordt gehasht opgeslagen en vervalt zodra de beheerder is aangemaakt. Deel hem niet met ouders of leraren. Een lege installatie kan zonder deze serverautorisatie niet worden geclaimd. Een bestaande schoolinstallatie wordt hiermee niet heropend.

Meld aan met het opgegeven e-mailadres en wachtwoord. Je gaat verder naar **School inrichten**:

1. Schoolgegevens: logo, openingstijden en contactgegevens.
2. Schooljaar en groepen: datums controleren, groepen aan het juiste schooljaar koppelen. Dit maakt de jaarlijkse ouderchat mogelijk. Dit is nog geen automatische schooljaarovergang.
3. Medewerkers: e-mailadres, toegewezen groepen en de afzonderlijke functie-vinkjes. Leraren worden geen technische beheerders.
4. Leerlingen en ouders importeren: Excel/CSV eerst controleren in het importvoorbeeld. De school controleert de bevoegdheid van elke ouder en de kindkoppelingen.
5. Accounts uitnodigen: stuur per account een persoonlijke activatiemail. De ontvanger stelt zelf een wachtwoord in en logt daarna in met het geregistreerde e-mailadres. Ook geïmporteerde ouderaccounts staan hier.
6. Extra e-mailcode: stuur eerst een controlecode naar de beheerder en vul deze in. Pas daarna wordt de code bij aanmelden verplicht voor alle schoolaccounts. Alle actieve accounts moeten vooraf een gecontroleerd e-mailadres hebben; configureer en test SMTP eerst.

De inrichting blijft bereikbaar via **School inrichten en beheren** op het beheerdersscherm, via Instellingen (ook mobiel) en via `/accounts/inrichten/`. Bestaande beheerders kunnen deze stappen ook gebruiken. Dagelijks werk gebeurt in het portaal; de technische `/admin/` blijft voor de vertrouwde instantiebeheerder. Eén installatie bedient één school. Het eerste beheerdersaccount heeft technische superuserrechten; maak leraren uitsluitend via Medewerkers aan.

Er worden geen demoaccounts aangemaakt. Voer `seed_demo` en `seed_fase2` niet uit op de schoolinstallatie. Het bestaande interactieve commando `setup_school` blijft beschikbaar voor ervaren beheerders als alternatief voor de browserwizard; gebruik één van beide routes.

Google/Microsoft-login, sms-login en passkeys zijn niet geïmplementeerd. Het telefoonnummer is een contactgegeven, geen toegangsbewijs. E-mailcodes zijn een extra controle en geen phishingbestendige MFA. Configureer geen verplichte externe identiteitsdienst om de zelfstandige installatie te laten werken.

## 7. Mail controleren

De standaard SMTP-backend gebruikt `EMAIL_*`. Test aflevering bij een eigen testaccount, inclusief spammap. Je kunt vanuit de beheerconsole een fictieve testmail naar jezelf sturen:

```bash
docker compose exec web python manage.py shell
```

Voer daar uit, met het eigen testadres:

```python
from django.core.mail import send_mail
send_mail("SchoolBrug test", "Dit is een fictieve installatietest.", None, ["beheerder@school.example"])
```

Sluit af met `exit()`. Controleer daarna ook de gewone wachtwoordherstelroute. Een geslaagde SMTP-aanroep bewijst nog geen aflevering in de inbox.

Zet **Extra e-mailcode bij aanmelden vereist** pas aan als alle gebruikers, ook de beheerder, een gecontroleerd werkend mailadres hebben. De codes zijn geen vervanging voor phishingbestendige beheer-MFA; dit blijft een releasepunt. SMS-login is niet ingebouwd.

## Pushmeldingen instellen

```bash
docker compose exec web python manage.py generate_push_keys
```

Zet de gegenereerde `WEBPUSH_PRIVATE_KEY` en `WEBPUSH_PUBLIC_KEY` in `.env`. Houd de privésleutel geheim. Vul `WEBPUSH_SUBJECT=mailto:beheerder@school.example` in en vervang het voorbeeldadres.

```bash
docker compose --profile push up --build -d --force-recreate web push-worker
docker compose logs --tail=100 push-worker
```

De private/public key vormen een paar; vervang ze niet bij elke herstart. Ouders openen de installatiehulp op `/installeren/`, voegen SchoolBrug toe aan hun beginscherm en schakelen meldingen in via Instellingen. iPhone-beginschermpush vereist een ondersteunde iOS-versie (vanaf 16.4). Een website kan de systeembevestiging voor installatie of meldingen niet overslaan.

Test een nieuw bericht met de app open, op de achtergrond en bij vergrendeld scherm. Een oude mededeling levert niet vanzelf een nieuwe push op na het aanzetten. Browserpush gebruikt Apple/Google/Mozilla-infrastructuur; internet is nodig. De app verstuurt een algemene melding, niet de leerlingnaam of volledige berichtinhoud op het vergrendelscherm. Dempen, lezen en dagelijkse stiltemodus beïnvloeden aflevering. Zet op gedeelde apparaten meldingen uit vóór uitloggen.

Een badge in de navigatie is iets anders dan een push: ongelezen gesprekken worden roze gemarkeerd; nieuwe/gewijzigde agenda-items hebben een eigen teller. Bekijken wist de eigen status, ook voor een tweede toestel na verversen. Een verplichte ontvangstbevestiging blijft een aparte handeling.

## 8. Back-up en herstel

Vanaf de projectmap, met Python 3 en Docker-toegang op de beheercomputer:

```bash
python3 deploy/backup.py /beveiligde/externe/backups
```

Het script stopt `web` tijdelijk, maakt een PostgreSQL-dump en kopieert privémedia. Het start de webcontainer in een `finally`-blok opnieuw. Alleen volledig afgeronde mappen verliezen `.incomplete`. Het script maakt geen planning en verwijdert geen oude back-ups. Regel frequentie, bewaring, versleuteling en controle zelf. Bewaar `.env` en de bijpassende broncode apart; beide zijn nodig voor betrouwbaar herstel. Een kopie op dezelfde pc beschermt niet tegen verlies van die pc.

### Herstel eerst oefenen op een aparte machine

Gebruik een aparte, lege herstelinstallatie met de juiste broncode en instellingen. Houd de productie-installatie intact. Zorg dat de test geen mails of pushmeldingen aan echte ouders verstuurt; start geen pushworker. Pas voor het later openen de hostnaam aan naar een eigen testhost.

**De volgende `pg_restore --clean`-opdracht vervangt gegevens in de geselecteerde database. Gebruik hem uitsluitend in de gecontroleerde, lege herstelinstallatie.** Controleer werkmap, Compose-project, volumes en back-uppaden vooraf.

```bash
docker compose up -d db
docker compose create web
docker compose cp /backup/schoolbrug-BACKUP/database.dump db:/tmp/restore.dump
docker compose exec -T db pg_restore -U schoolbrug -d schoolbrug --clean --if-exists --no-owner --no-acl /tmp/restore.dump
docker compose cp /backup/schoolbrug-BACKUP/media/. web:/app/media
docker compose run --rm --no-deps --user root web chown -R 10001:10001 /app/media
docker compose run --rm --no-deps web python manage.py migrate --noinput
```

Vervang de back-uppaden. Start daarna `web` en `proxy` alleen als de testhost, poorten en mailopvang zijn ingericht:

```bash
docker compose up -d web proxy
```

Controleer aanmelden, ouder-kindkoppeling, een bijlage, schoollogo, agenda en een boeking. Leg datum en resultaat van de hersteltest vast. Schakel terug naar echte dienstverlening pas volgens de eigen herstelprocedure.

## 9. Updates en dagelijks beheer

1. Maak een back-up en noteer de huidige broncodeversie.
2. Probeer de gewenste update en migraties in een testinstallatie.
3. Haal de beoordeelde broncode op; behoud `.env` en Docker-volumes.
4. Stop bij een wijziging ook de actieve pushworker tijdens het onderhoud. Start na de update met hetzelfde pushprofiel als je dat gebruikt.
5. Bouw en start:

```bash
docker compose up --build -d
```

Met push:

```bash
docker compose --profile push up --build -d
```

Controleer healthcheck, aanmelden, media en meldingen. Migraties draaien automatisch bij starten. Oude dubbele boekingen kunnen een migratie blokkeren; los dat na een back-up gecontroleerd op. Draai niet zomaar oude code tegen een inmiddels gewijzigde database; gebruik bij terugzetten de bijpassende back-up.

`docker compose stop` stopt zonder de volumes te verwijderen. **Gebruik niet `docker compose down -v` op een schoolinstallatie:** daarmee kunnen database en uploads worden verwijderd. Controleer ook schijfruimte, certificaatvernieuwing, mailfouten en back-ups. Houd OS, Docker en afhankelijkheden onderhouden.

## 10. Acceptatie vóór uitnodigen van ouders

- HTTPS werkt vanaf buiten school zonder waarschuwing; opnieuw opstarten en herstel zijn getest.
- Ouders zien uitsluitend hun eigen kinderen en bevoegde school-/groepsinformatie; leraren uitsluitend hun toegewezen rechten.
- Ouderactivatie, wachtwoordherstel, berichten, bestanden, agenda, gespreksboeking en absentie werken met fictieve accounts.
- iPhone en Android zijn fysiek getest, inclusief PWA, nieuwe push en uitloggen op een gedeeld toestel.
- De school heeft beheer, privacybeleid, bewaartermijnen, toegang en incidentafhandeling geregeld.
- Open releasepunten zoals uitgebreidere toestemmingen, schooljaarovergang, beheer-MFA en onafhankelijke beveiligingsreview zijn beoordeeld. De software is nog niet productiegereed verklaard.

## 11. Problemen oplossen

| Probleem | Eerste controle |
| --- | --- |
| 80/443 al bezet | Bestaande webserver; aparte host of ICT-proxy-inrichting nodig |
| Geen vertrouwd HTTPS | DNS A/AAAA, klok, inkomende poorten en proxylogs; niet de waarschuwing negeren |
| Aanmelding/CSRF faalt | Alleen hostnaam in `SCHOOLBRUG_HOST`, correcte HTTPS-URL, envwijziging door containerherstart toepassen |
| Ouders zien geen klas | Actieve gebruiker/leerling, juiste ouder-kindkoppeling, groep en schooljaar |
| Mail ontbreekt | SMTP-instellingen, afzender, TLS/relayvoorwaarden, spammap en logs |
| Push ontbreekt | VAPID-paar, worker, toestemming, dempen/stiltemodus, nieuw bericht en internet |
| Oude opmaak | Ververs de pagina of sluit/open de PWA; controleer dat de nieuwe build draait |
| Achter `/schoolbrug/` werkt niet | Gebruik een subdomein; een directe subpadinstallatie is nog niet ondersteund |

## Bronnen

- [Docker Engine installeren](https://docs.docker.com/engine/install/ubuntu/)
- [Caddy en automatische HTTPS](https://caddyserver.com/docs/automatic-https)
- [PWA-installatie en platformverschillen](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable)
- [Apple: website als app toevoegen](https://support.apple.com/en-gb/guide/iphone/iphea86e5236/27/ios/27)
- [GitHub Pages is statische hosting](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)

## Controles bij v0.10

- Beheerderinrichting: `/accounts/inrichten/`; eerste lege installatie: `begin_setup` en `/accounts/setup/`.
- PostgreSQL blijft de productiedatabase. Testinstellingen schakelen proxyvertrouwen expliciet uit; productie vertrouwt alleen de afgeschermde proxy die het echte client-IP als laatste X-Forwarded-For-element toevoegt.
- Nieuwe migraties: eenmalige installatieautorisatie en herkenbare bijlaggegevens. Maak vooraf een back-up; behoud de volumes en `.env`.
- Oude leerlingprofielfoto's worden na een geslaagde databasecommit uit de actieve opslag verwijderd als ze nergens meer als leerlingfoto worden gebruikt. Back-ups hebben een afzonderlijk bewaarbeleid; de wijziging wist geen historische back-ups.
- `deploy/back-up.sh` verwijst voortaan naar `deploy/backup.py`. Dit controleert het PostgreSQL-archiefformaat en schrijft SHA-256-controlesommen voor dump en media. Dit vervangt geen echte herstelproef. Oude back-ups worden niet automatisch verwijderd.
- Instellingen → Meldingen op dit apparaat → Testmelding sturen test uitsluitend het huidige, aangemelde apparaat. De melding bevat geen leerlinggegevens. Een geaccepteerde pushaanvraag bewijst geen ontvangst: controleer het fysieke toestel, ook wanneer de PWA gesloten is.
- Activatiemails en inlogcodes vereisen echte SMTP-bezorging. De lokale PWA-test gebruikt consolemail; die bewijst geen ontvangst in een mailbox. Schakel daar geen verplichte e-mailcodes in zonder eerst werkende SMTP in te richten.
- Stel bewaarbeleid en privacyprocessen afzonderlijk vast. Per-doeltoestemmingen, volledige jaarovergang, sterke beheer-MFA en onafhankelijke beveiligingsreview blijven open releasecriteria.

Zie ook [Kinddossier en resultaten](kinddossier.md).


## v0.175

[Gemak, accounts en optionele externe aanmelding](gemak-v0175.md)
