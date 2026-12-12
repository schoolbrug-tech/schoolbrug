---
layout: default
home: ../index.html
title: Installeren met Git — Nederlands
lang: nl
---
# SchoolBrug met Git en de installatiehulp

[Documentatie](../index.md) · [Uitgebreide installatie](installatie.md) · [English](../en/git-installation.md)

Git haalt de broncode op. Docker Compose draait de toepassing met database en HTTPS-proxy. Er bestaat geen algemeen `git install`-commando.

Benodigd op de beheercomputer/server: Git, Python 3 (3.10 of nieuwer), Docker en Docker Compose met Linux-containers. Windows, Linux en macOS kunnen deze route gebruiken wanneer die vereisten zijn ingericht. Met `--install-tools` kan de hulp ontbrekende Git/Docker-hulpmiddelen via de aanwezige pakketbeheerder installeren. Hij configureert geen router, firewall of DNS en installeert Python niet. Zorg eerst voor het echte schooldomein en de bereikbaarheid op poorten 80/443.

```bash
git clone https://github.com/schoolbrug-tech/schoolbrug.git
cd schoolbrug
python3 install.py --install-tools
```

Op Windows mag het laatste commando `py install.py --install-tools` zijn. Versie v0.15 bevat deze installatiehulp en de automatische updater. Git en Python moeten beschikbaar zijn om deze korte Git-route te starten.

De hulp kiest de nieuwste gepubliceerde genummerde release (inclusief pilotreleases), vraagt de domeinnaam, maakt `.env` met unieke willekeurige geheimen, bouwt/start de containers en opent een lege installatie met een eenmalige sleutel. Het schoolaccount maak je daarna in de browser aan. Er komen geen demoaccounts. Bestaande `.env`, accounts en volumes worden behouden. Een bestaand `.env` met ontbrekende geheimen wordt niet automatisch gerepareerd of overschreven.

Alleen controleren, zonder wijzigingen:

```bash
python3 install.py --check
```

Alleen configuratie voorbereiden, zonder containers te starten:

```bash
python3 install.py --host ouders.jouwschool.nl --prepare-only
```

Op Unix krijgt een nieuw `.env` bestandsmodus 600. Beperk op Windows zelf de bestandsrechten tot de bevoegde beheerder. Deel `.env` en de eenmalige sleutel niet en upload ze niet naar GitHub.

SMTP, push, back-up/herstel en bereikbaarheid van buiten de school blijven afzonderlijke stappen in de volledige handleiding. De hulp controleert lokale containergezondheid; dit bewijst nog geen werkend openbaar certificaat of bezorging van e-mail/push. Gebruik voor updates een geteste back-up en de upgradeprocedure; `git pull` alleen is geen volledige upgrade.

## Opnieuw uitvoeren: bijwerken of overslaan

Voer in dezelfde oorspronkelijke Git-map uit:

```bash
python3 install.py
```

De hulp controleert de nieuwste gepubliceerde genummerde release, inclusief pilotreleases. Nieuwe broncode wordt alleen als veilige Git-fast-forward toegepast. Een hogere lokale ontwikkelversie wordt niet teruggezet en eigen codewijzigingen worden niet gestasht, gereset of overschreven.

Als code, configuratie en containergezondheid al overeenkomen, gebeurt er niets: geen rebuild, containervervanging of extra back-up. Bij een wijziging of herstart wordt eerst een bestaande database met privémedia geback-upt. De back-upmap staat standaard naast de checkout; kies een andere beveiligde map met `--backup-dir`. Een back-up bevat ook `configuration.env`: dit is geheim en mag niet op GitHub of een publieke website komen. Bewaar een kopie buiten deze pc/server.

Na de back-up blijven web en bestaande pushworker tijdens de wijziging gestopt. Daarna volgen code, build en database-migraties. Pas na een gezonde start wordt de lokale installatiestatus bijgewerkt. Een mislukte back-up blokkeert de update. Bij een mislukte migratie volgt geen automatische databaseterugzetting; de beheerder controleert de fout en gebruikt zo nodig de herstelprocedure. Een lopende pushworker wordt bij een geslaagde update opnieuw gestart.

Opties:

- `--check`: alleen vereisten controleren; niets installeren of wijzigen.
- `--install-tools`: alleen ontbrekende hulpmiddelen via pakketbeheer installeren, na een bevestiging. WinGet/Homebrew moeten aanwezig zijn; Debian/Ubuntu vragen sudo/root. Bestaande geschikte hulpmiddelen worden niet opnieuw geïnstalleerd of automatisch naar de nieuwste hoofdversie gebracht.
- `--yes`: bevestigt alleen de installatievraag voor ontbrekende hulpmiddelen. OS-bevestigingen en licentievoorwaarden blijven mogelijk.
- `--local`: gebruik bewust deze gecontroleerde checkout of uitgepakte ZIP, zonder release op te halen. Bestaande data wordt ook dan vóór een wijziging geback-upt.
- `--refresh-images`: vernieuw bewust containerimages binnen de ingestelde versies en bouw opnieuw. Dit is geen volledige OS-upgrade.

`.schoolbrug-installation.json` bevat lokale status, geen inloggeheimen. `.schoolbrug-update.lock` voorkomt twee gelijktijdige installers. Beide blijven buiten Git en de Docker-image. Na een harde onderbreking kan een lock achterblijven; verwijder deze alleen nadat je hebt vastgesteld dat er geen installer meer draait.

De pakketroute gebruikt [WinGet](https://learn.microsoft.com/en-us/windows/package-manager/winget/), [Homebrew Docker Desktop](https://formulae.brew.sh/cask/docker-desktop), of de ingestelde Debian/Ubuntu-pakketbronnen. Andere distributies, ontbrekend pakketbeheer, virtualisatie of Docker-servicerechten vragen handmatige inrichting. Het script accepteert geen voorwaarden namens de beheerder en voert geen gedownloade shellscripts uit.
