---
layout: default
title: SchoolBrug — documentatie / documentation
lang: nl
---
# SchoolBrug installeren / Installing SchoolBrug

Zelfgehoste, open source communicatie tussen school en ouders. Self-hosted, open source communication between schools and parents.

## Begin hier / Start here

| Taal / language | Gewone taal / plain language | Technische uitleg / technical explanation |
| --- | --- | --- |
| Nederlands | [Wat is SchoolBrug?](nl/uitleg.md) | [Hoe werkt het technisch?](nl/techniek.md) |
| English | [What is SchoolBrug?](en/overview.md) | [How does it work technically?](en/architecture.md) |

## Help mee / Join in

**School-ICT-beheerders, ouders, leraren en ontwikkelaars: test mee en help SchoolBrug verbeteren. Je hoeft niet te kunnen programmeren.** Meld onduidelijke uitleg, een testbevinding of een verbeteridee met uitsluitend fictieve gegevens. [Zo kun je bijdragen](https://github.com/schoolbrug-tech/schoolbrug/blob/main/CONTRIBUTING.md).

**School IT staff, parents, teachers and developers: please test and help improve SchoolBrug. Coding is not required.** Report unclear instructions, a test finding or an improvement idea using fictional data only. [How to contribute](https://github.com/schoolbrug-tech/schoolbrug/blob/main/CONTRIBUTING.en.md).

## Installatie / Installation

| Taal / language | Eenvoudig / simplified | Uitgebreid / full |
| --- | --- | --- |
| Nederlands | [Snelstart](nl/snelstart.md) | [Installatie en beheer](nl/installatie.md) |
| English | [Quick start](en/quickstart.md) | [Installation and administration](en/installation.md) |

De snelstart helpt de school een beperkte pilot opzetten met hulp van een ICT-beheerder. De uitgebreide versie is voor degene die de server, DNS, back-ups en updates beheert. Deze handleidingen beschrijven de code gecontroleerd op **11 december 2026**; er is nog geen genummerde publieke release vastgesteld.

The quick start helps a school set up a limited pilot with an IT administrator. The full guide is for the person managing the server, DNS, backups and updates. These guides describe the code reviewed on **11 December 2026**; no numbered public release has been established yet.

## Waar draait SchoolBrug? / Where does SchoolBrug run?

Een eigen subdomein, bijvoorbeeld `https://ouders.school.example`, is de ondersteunde standaardopstelling. `/schoolbrug/` op een bestaande website is nog geen ondersteunde installatielocatie. Een link of doorverwijzing vanaf de schoolwebsite kan wel.

A dedicated subdomain such as `https://parents.school.example` is the supported standard deployment. `/schoolbrug/` under an existing website is not a supported installation path yet. A link or redirect from the school website is possible.

Deze GitHub Pages-site bevat alleen openbare documentatie. De Python-app, database, accounts en uploads draaien op de schoolserver, niet op GitHub Pages. Publiceer uitsluitend broncode en fictieve voorbeelden.

This GitHub Pages site contains public documentation only. The Python application, database, accounts and uploads run on the school server, not GitHub Pages. Publish source code and fictional examples only.

## Status

SchoolBrug is een **pilotversie**, geen onafhankelijk goedgekeurde productieoplossing. Er zijn geen SchoolBrug-softwarelicentiekosten; hosting, stroom, internet, opslag, back-ups en beheer kunnen wel kosten geven. Betalingen en externe schooladministratieconnectors vallen buiten scope. Vertalen staat voorlopig uit. De bestaande pc-test gebruikt tijdelijke lokale certificaten; die horen niet bij een normale publieke installatie voor ouders.

SchoolBrug is a **pilot**, not an independently approved production system. There are no SchoolBrug software licence fees; hosting, electricity, internet, storage, backups and administration can still cost money. Payments and external school-administration connectors are out of scope. Translation is disabled for now. The existing PC test uses temporary local certificates; those are not part of a normal public deployment for parents.

[Deze documentatie publiceren op GitHub Pages / Publishing this documentation](github-pages.md)

## v0.176 bekijken / See v0.176

Groepsbeheer / Group management — fictieve gegevens / fictional data:

![SchoolBrug desktop](assets/screenshots/desktop.jpg)

Mobiele browserweergave / Mobile browser viewport (390 × 844):

<img src="assets/screenshots/mobile.jpg" alt="SchoolBrug mobile parent portal" width="300">

De nieuwe browserwizard begeleidt de school bij de eerste beheerder, schoolgegevens, groepen, lerarenrechten en activatiemails. / The new browser wizard guides the school through administrator creation, school details, groups, teacher capabilities and activation emails.

## Nieuw in v0.15 / New in v0.15

- [Kinddossier](nl/kinddossier.md) / [Child records](en/child-record.md)
- [Installeren met Git](nl/git-installatie.md) / [Install with Git](en/git-installation.md)


## Nieuw in v0.16 / New in v0.16

- [Gezondheid en afspraken](nl/gezondheid.md) / [Health information and arrangements](en/health.md)
- v0.16: kritisch / critical. v0.17: normale uitbreidingen / normal improvements. v0.175: lage prioriteit / low priority.


## Nieuw in v0.17 / New in v0.17

- [Uitgebreid portaal](nl/portaal-v017.md) / [Expanded portal](en/portal-v017.md)


## Nieuw in v0.175 / New in v0.175

- [Gemak, hulp en eigen account](nl/gemak-v0175.md) / [Convenience, help and your account](en/comfort-v0175.md)


## v0.176 — Groepsbeheer / Group management

- [Groepen rangschikken en leerlingindelingen corrigeren](nl/groepsbeheer.md) / [Group order and placement corrections](en/group-management.md)
