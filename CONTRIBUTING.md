# Bijdragen aan SchoolBrug

**Nederlands** · [English](CONTRIBUTING.en.md)

## Welkom: je hoeft niet te kunnen programmeren

We zoeken actief school-ICT-beheerders, ouders, leraren en ontwikkelaars om SchoolBrug te testen en mee te verbeteren. Kies wat bij je past:

| Jij bent… | Daarmee help je |
| --- | --- |
| Ouder of leraar | Een taak proberen, onduidelijke tekst aanwijzen, mobiele bediening controleren |
| ICT-beheerder | Installatie, HTTPS, updates, mail, meldingen en herstel testen |
| Ontwikkelaar | Een fout oplossen, toegankelijkheid verbeteren of een kleine functie bouwen |
| Schrijver of vertaler | De eenvoudige of technische uitleg verbeteren in Nederlands en Engels |

## Een bevinding of idee delen

Gebruik [Testbevinding](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=test_report.md) voor een proef, [Fout melden](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=bug_report.md) voor een reproduceerbare fout of [Verbetering voorstellen](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=feature_request.md) voor een idee. Beschrijf wat je probeerde, wat je verwachtte en wat er gebeurde. Vermeld browser en besturingssysteem; geen persoonlijke gebruikersnaam, computernaam of echt schooladres.

Gebruik uitsluitend fictieve gegevens. Anonimiseer screenshots en logs vóór delen. Publiceer geen leerlinggegevens, privéberichten, wachtwoorden, tokens, activatielinks of productieback-ups. Meld beveiligingsproblemen via [Private Vulnerability Reporting](https://github.com/schoolbrug-tech/schoolbrug/security/advisories/new).

## Code en technische controles

Gebruik een aparte branch en fictieve demo- of testdata. Beschrijf in een pull request het probleem, het nieuwe gedrag en de uitgevoerde controles. Neem bij modelwijzigingen de migratie en een upgradepad voor bestaande scholen mee. Een schemawijziging mag niet stilzwijgend afspraken, privacykeuzes of ouderkoppelingen veranderen.

Installeer met `requirements-lock.txt`, zet lokaal `DJANGO_DEBUG=1` en voer `manage.py test` en `manage.py makemigrations --check --dry-run` uit. Gelijktijdigheid moet op PostgreSQL worden getest. De meegeleverde GitHub Actions-workflow controleert SQLite en PostgreSQL. Bekijk de actuele resultaten in [Actions](https://github.com/schoolbrug-tech/schoolbrug/actions).

Test wijzigingen aan autorisatie met minstens twee scholen, twee groepen en meerdere verzorgers. Alle mutaties gebruiken POST met CSRF. Uploads blijven privé en mogen niet als publieke mediabestanden door de proxy worden aangeboden. De serviceworker mag geen leerlinggegevens offline cachen.

Test nieuwe schermen op een smalle telefoon en een desktop. Houd Groepen, Agenda, Berichten en Instellingen herkenbaar. Gebruik gewone Nederlandse labels. Nieuwe functies mogen geen verplichte betaalde dienst introduceren. De communicatiebasis blijft zelfstandig en vereist geen externe schooladministratie of betaalmodule.

Commit geen `.env`, databases, uploads, productieback-ups, activatielinks, pushregistraties of echte leerlinggegevens. Wijzigingen aan afhankelijkheden komen in zowel `requirements.txt` als `requirements-lock.txt`. Leg wijzigingen in de installatie en beheerprocedure tegelijk met de code vast.

Bij een latere mobiele client: gebruik dezelfde autorisatieregels; een schoolserver moet configureerbaar blijven. Native iOS/Android-publicatie en echte toesteltests vallen buiten de huidige PWA-oplevering.
