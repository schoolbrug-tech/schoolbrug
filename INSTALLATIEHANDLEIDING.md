# SchoolBrug installeren

De actuele installatiehandleidingen staan in de map `docs/`:

| Taal | Eenvoudig | Uitgebreid |
| --- | --- | --- |
| Nederlands | [Snelstart](docs/nl/snelstart.md) | [Installatie en beheer](docs/nl/installatie.md) |
| English | [Quick start](docs/en/quickstart.md) | [Installation and administration](docs/en/installation.md) |

Gebruik voor de huidige versie een eigen subdomein, bijvoorbeeld `ouders.school.example`. Een directe installatie onder `/schoolbrug/` op een bestaande website is nog niet ondersteund; een link of doorverwijzing naar het subdomein kan wel.

De standaard Docker Compose-installatie gebruikt PostgreSQL, Gunicorn en Caddy met publieke HTTPS. De lokale PWA-test met poorten 8080/8443 en een tijdelijke test-CA is een andere opstelling. Er worden bij een normale installatie geen demoaccounts aangemaakt. Vertalen staat voorlopig uit.

Zie [GitHub Pages publiceren](docs/github-pages.md) voor de documentatiesite. De schoolapp en schoolgegevens blijven op de eigen server; GitHub Pages host alleen openbare documentatie.

## Bestaande database

Maak voor een update een geteste back-up en behoud `.env` en Docker-volumes. Oude dubbele gespreksboekingen kunnen een migratie blokkeren; los dit gecontroleerd op. Historische absenties blijven bij de uitbreiding met einddata eendaagse meldingen; nieuwe ziekmeldingen kunnen doorlopen. Privacyvoorkeuren worden niet stilzwijgend als toestemming ingevuld. De nieuwe leesstatus en schoolinformatie gebruiken eigen database-migraties, die bij starten worden toegepast.

Gebruik voor de standaard Compose-inrichting `deploy/backup.py` en de herstelprocedure in de uitgebreide handleiding. `deploy/back-up.sh` verwijst naar hetzelfde Python-script.

## Eerste installatie via de browser

Voer op de server `docker compose exec web python manage.py begin_setup` uit en open `/accounts/setup/`. Gebruik de eenmalige sleutel om school en beheerder met e-mailadres aan te maken. Meld aan en volg de inrichting voor schoolgegevens, schooljaar/groepen, lerarenrechten, import en activatiemails. Zie de uitgebreide NL/EN-handleidingen hierboven. Bestaande beheerders openen `/accounts/inrichten/`.

## v0.15: installatie en updates

Zie [Git-installatie](docs/nl/git-installatie.md) / [Git installation](docs/en/git-installation.md). De hulp controleert de nieuwste genummerde gepubliceerde release, inclusief pilots. Alleen ontbrekende hulpmiddelen worden met de expliciete optie --install-tools via pakketbeheer geïnstalleerd. Actuele gezonde installaties worden overgeslagen; wijzigingen worden vooraf geback-upt. Back-ups bevatten ook configuration.env: behandel de volledige back-up als geheim. Eigen broncodewijzigingen, downgrades en mislukte back-ups blokkeren een update. Bij migratiefouten is een bewuste herstelprocedure nodig. De code en dossiers van de school blijven behouden.
