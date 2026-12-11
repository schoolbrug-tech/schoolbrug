---
layout: default
home: ../index.html
title: Technische uitleg
lang: nl
---
# SchoolBrug — technische uitleg

[Startpagina](../index.md) · [Gewone taal](uitleg.md) · [Installatie](installatie.md) · [English](../en/architecture.md)

## Architectuur

```text
Browser / geïnstalleerde PWA
            | HTTPS
          Caddy
            | intern containernetwerk
     Django + Gunicorn -------- PostgreSQL
            |
       privémediavolume

Pushworker ---> browser-pushdienst ---> toestel
```

Python/Django levert servergerenderde HTML, formulieren, sessies en beheerschermen. CSS en beperkt JavaScript verzorgen de mobiele bediening, installatiehulp en pushregistratie. WhiteNoise levert statische bestanden. Er is geen afzonderlijke native mobiele client.

De standaard Compose-opstelling publiceert alleen Caddy op poort 80/443. De database en webcontainer zijn niet rechtstreeks publiek bereikbaar. Caddy beheert HTTPS; Gunicorn verwerkt applicatieverzoeken. Database en uploads gebruiken blijvende volumes.

## Functionele modules

| Module | Verantwoordelijkheid |
| --- | --- |
| `accounts` | School, gebruikers, groepen, rollen, toegang, schoolinformatie en audit |
| `students` | Leerlingen, ouder-kindkoppelingen, import en privacyvoorkeuren |
| `communication` | Gesprekken, berichten, bijlagen, push, bevestigingen en formulieren |
| `agenda` | Agenda-items, maand/lijstweergave, leesstatus en iCal/ICS |
| `conversations` | Beschikbaarheid en boekingen voor oudergesprekken |
| `activities` | Activiteiten, inschrijvingen en vrijwilligersvragen |
| `absences` | Afwezigheid, doorlopende ziekte en beter melden |
| `portal` | Privédocumenten en eenvoudige akkoordregistratie |

## Toegang en gegevens

Toegang wordt op de server gecontroleerd per school, groep, kind en medewerkerrecht. Een verborgen knop is geen autorisatie. Ouders gebruiken een door school gecontroleerde kindkoppeling; leraren krijgen toegewezen groepen. De globale Django-beheeromgeving vraagt instantiebeheerrechten.

Mutaties gebruiken POST met CSRF. Productie gebruikt HTTPS en veilige sessiecookies. Inlogbegrenzing en een basis-auditlog zijn aanwezig. Bestanden worden via geautoriseerde downloadviews geleverd; het mediavolume is geen openbare map. Foto’s en logo’s krijgen formaat-/omvangcontrole en bewerking om metadata te verwijderen. Dit vervangt geen onafhankelijke beveiligingsreview.

PostgreSQL-transacties en constraints bewaken onder meer boekingen en capaciteit. SQLite is voor lokale demonstratie en voert de PostgreSQL-specifieke gelijktijdigheidstests niet uit.

## Een bericht van verzenden tot lezen

1. De server controleert of de afzender de doelgroep mag bereiken.
2. Het bericht, de ontvangers en eventuele bijlagen worden opgeslagen.
3. Voor meldingen wordt werk voor de pushworker klaargezet.
4. De worker controleert onder meer toegang, leesstatus, dempen en stiltemodus vóór aflevering.
5. Een ouder opent het gesprek; de server werkt de eigen leesstatus bij.

Een expliciete ontvangstbevestiging is een aparte handeling. Push gebruikt de browserleverancier en is geen bewijs dat een bericht is gelezen. De melding bevat een algemene tekst; de inhoud wordt na aanmelden in SchoolBrug opgehaald.

## PWA en hosting

Manifest, iconen en serviceworker ondersteunen installatie en meldingen op geschikte browsers/toestellen. De serviceworker bewaart geen leerlinggegevens in een offline cache. De huidige standaard verwacht een eigen hostnaam op de domeinroot, bijvoorbeeld `ouders.school.example`; een directe installatie onder een subpad is nog niet ondersteund.

## Ontwikkelen en testen

Gebruik Python 3.12 en `requirements-lock.txt`, een eigen branch en fictieve gegevens. Voer tests en migratiecontrole uit volgens [CONTRIBUTING](https://github.com/schoolbrug-tech/schoolbrug/blob/main/CONTRIBUTING.md). GitHub Actions controleert SQLite en PostgreSQL. Controleer daarnaast echte mobiele toestellen, SMTP, HTTPS en herstel; een testsuite alleen bewijst geen gebruiksklare schoolinstallatie.

Voer modelwijzigingen met migraties en een upgradepad in. Test rechten met meerdere scholen, groepen en verzorgers. Bewaar configuratiegeheimen buiten Git. Documenteer dependencywijzigingen en beheerconsequenties in dezelfde pull request.

## Waar bijdragen waardevol zijn

ICT-beheerders kunnen installatie, herstel en bereikbaarheid testen. Ouders kunnen mobiele bruikbaarheid en duidelijke taal beoordelen. Ontwikkelaars kunnen helpen met toegangscontrole, toegankelijkheid, schooljaarovergang, gedetailleerde toestemmingen en beheerbeveiliging. Zie [testbevindingen](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=test_report.md) en [verbeterideeën](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=feature_request.md).
