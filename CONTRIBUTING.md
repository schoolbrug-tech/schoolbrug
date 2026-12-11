# Bijdragen aan SchoolBrug

Gebruik een aparte branch en fictieve demo- of testdata. Beschrijf in een pull request het probleem, het nieuwe gedrag en de uitgevoerde controles. Neem bij modelwijzigingen de migratie en een upgradepad voor bestaande scholen mee. Een schemawijziging mag niet stilzwijgend afspraken, privacykeuzes of ouderkoppelingen veranderen.

Installeer met `requirements-lock.txt`, zet lokaal `DJANGO_DEBUG=1` en voer `manage.py test` en `manage.py makemigrations --check --dry-run` uit. Gelijktijdigheid moet op PostgreSQL worden getest. De meegeleverde GitHub Actions-workflow doet dit na publicatie voor SQLite en PostgreSQL; deze workflow is voorbereid, nog niet op GitHub uitgevoerd.

Test wijzigingen aan autorisatie met minstens twee scholen, twee groepen en meerdere verzorgers. Alle mutaties gebruiken POST met CSRF. Uploads blijven privé en mogen niet als publieke mediabestanden door de proxy worden aangeboden. De serviceworker mag geen leerlinggegevens offline cachen.

Test nieuwe schermen op een smalle telefoon en een desktop. Houd Groepen, Agenda, Berichten en Instellingen herkenbaar. Gebruik gewone Nederlandse labels. Nieuwe functies mogen geen verplichte betaalde dienst introduceren. De communicatiebasis blijft zelfstandig en vereist geen externe schooladministratie of betaalmodule.

Commit geen `.env`, databases, uploads, productieback-ups, activatielinks, pushregistraties of echte leerlinggegevens. Wijzigingen aan afhankelijkheden komen in zowel `requirements.txt` als `requirements-lock.txt`. Leg wijzigingen in de installatie en beheerprocedure tegelijk met de code vast.

Bij een latere mobiele client: gebruik dezelfde autorisatieregels; een schoolserver moet configureerbaar blijven. Native iOS/Android-publicatie en echte toesteltests vallen buiten de huidige PWA-oplevering.
