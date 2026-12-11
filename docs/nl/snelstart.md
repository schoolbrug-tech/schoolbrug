---
layout: default
home: ../index.html
title: Snelstart — Nederlands
lang: nl
---
# SchoolBrug: eenvoudige eerste installatie

[Documentatie](../index.md) · [Uitgebreide handleiding](installatie.md) · [English](../en/quickstart.md)

Voor een school die met hulp van een ICT-beheerder een kleine pilot wil starten. De commando’s hieronder zijn voor een Linux-server met Docker. Ouders hoeven niets op een server te installeren. Voor Windows/PowerShell staan de afwijkende stappen in de [uitgebreide handleiding](installatie.md#windows-11--powershell).

## 1. Laat de basis klaarzetten

Vraag de ICT-beheerder om:

- Een bijgewerkte, altijd ingeschakelde schoolserver of pc, zonder slaapstand.
- Docker Engine met Compose, Python 3 op de beheercomputer en een map met de SchoolBrug-broncode.
- Een adres zoals `ouders.school.example`, met DNS en publieke HTTPS-bereikbaarheid op poort 80/443.
- Een mailaccount of SMTP-relay voor wachtwoordherstel en een beveiligde back-uplocatie buiten de server.

Het voorbeeldadres is een placeholder. Gebruik de eigen schoolhostnaam. Een gewone websitehostingomgeving kan niet automatisch Docker en Python draaien. Gebruik geen bestaande websitepoort zonder afstemming met de beheerder.

## 2. Kies het adres

Gebruik bijvoorbeeld `https://schoolbrug.jouwschool.nl`. De gewone website kan op `https://www.jouwschool.nl` blijven staan. Laat daar een knop ‘SchoolBrug’ toevoegen.

De huidige versie werkt niet rechtstreeks onder `https://www.jouwschool.nl/schoolbrug/`. Dat adres kan wel naar het subdomein doorverwijzen. Ouders thuis moeten de server kunnen bereiken; alleen school-wifi is daarvoor onvoldoende.

## 3. Vul de instellingen in

Open een terminal in de broncodemap, waar `docker-compose.yml` staat:

```bash
cp .env.example .env
chmod 600 .env
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

Voer het laatste commando **twee keer** uit. Zet het eerste resultaat bij `DJANGO_SECRET_KEY` en het tweede bij `DB_PASSWORD` in `.env`. Houd beide geheim.

Vul ook `SCHOOLBRUG_HOST` in, bijvoorbeeld `schoolbrug.jouwschool.nl`, **zonder** `https://`, slash of poortnummer. Vul de `EMAIL_*`-instellingen en `DEFAULT_FROM_EMAIL` in met de SMTP-gegevens van de school; de standaard gebruikt poort 587 met STARTTLS. Upload `.env` nooit naar GitHub.

## 4. Start SchoolBrug

```bash
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

Wacht tot de web- en databasecontainer gezond zijn. De eerste build kan enkele minuten duren. De database wordt automatisch ingericht. Er komen **geen demoaccounts** in een normale installatie.

## 5. Maak de beheerder

Vervang schoolnaam en e-mailadres door die van de school:

```bash
docker compose exec web python manage.py setup_school --school "Mijn school" --username beheerder --email beheerder@jouwschool.nl
```

Kies zelf een sterk wachtwoord wanneer daarom wordt gevraagd. Open het eigen HTTPS-adres en meld aan. `Welkom123` hoort uitsluitend bij de lokale demo.

## 6. Richt de school in

1. Vul via **Schoolinformatie → Gegevens bewerken** het logo, openingstijden en contactgegevens in.
2. Gebruik de beheeromgeving `/admin/` voor groepen, schooljaar en medewerkers. Koppel leraren via roltoewijzingen aan hun klas.
3. Gebruik **Leerlingen en ouders importeren** voor Excel/CSV, of **Ouder registreren / kind koppelen**. Controleer de ouder-kindverbindingen voordat je toegang geeft.
4. Maak voor een ouder een persoonlijke activatielink. Hoe dit werkt staat in de [uitgebreide handleiding](installatie.md#ouders-activeren).

## 7. Test met enkele fictieve accounts

Controleer aanmelden, een bericht met foto, een activiteit, een oudergesprek en een absentiemelding. Test dat een ouder niets van andere klassen of kinderen kan zien. Test wachtwoordherstel via echte mail.

Ouders openen `https://schoolbrug.jouwschool.nl/installeren/`. Android kan een installatieknop tonen; de ouder bevestigt zelf. Op iPhone volgen ze Safari → Deel → Zet op beginscherm → Voeg toe. Met normaal vertrouwd HTTPS hoeven ouders geen certificaat te installeren.

Voor pushmeldingen zijn extra sleutels en de pushworker nodig: volg [Pushmeldingen instellen](installatie.md#pushmeldingen-instellen). Test de aflevering op de echte telefoons.

## 8. Maak en controleer een back-up

Vanaf de broncodemap, op een beheercomputer met Python 3 en Docker-toegang:

```bash
python3 deploy/backup.py /beveiligde/externe/backups
```

Vervang het pad door een bestaande, beveiligde back-uplocatie. SchoolBrug is tijdens de back-up kort niet beschikbaar. Bewaar ook `.env` en de bijbehorende broncodeversie veilig en apart. Laat herstel oefenen vóórdat je echte ouders uitnodigt.

**Klaar voor een beperkte pilot, niet automatisch voor brede uitrol.** Bespreek de nog openstaande beveiligings-, privacy- en beheerpunten met de school. Zie de [uitgebreide handleiding](installatie.md).
