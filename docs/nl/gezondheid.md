---
layout: default
home: ../index.html
title: Gezondheid en afspraken — Nederlands
lang: nl
---
# Gezondheid en afspraken

SchoolBrug v0.16 voegt een afgeschermd onderdeel per kind toe. Het is geen complete zorgadministratie of alarmdienst. Gebruik alleen noodzakelijke gegevens voor begeleiding en veiligheid op school. Stel vóór gebruik met de schoolverantwoordelijke de grondslag, toepasselijke uitzondering, toegang, controle en bewaartermijnen vast.

## Ouders

Open het leerlingprofiel en kies **Gezondheid en afspraken**. Kies **Informatie doorgeven** voor een allergie, relevant aandachtspunt, medicatieafspraak of overige noodzakelijke informatie. Bij medicijnen zijn de naam, aangeleverde instructie, eventuele bewaarplaats, tijden en het ouderverzoek afzonderlijke gegevens. Vermeld geen onnodige complete medische voorgeschiedenis.

Na doorgeven verschijnt het voorstel direct onder **Nieuw / nog niet doorgenomen**. Gekoppelde verzorgers en bevoegde medewerkers kunnen het zien; school moet het nog doornemen. Bij een spoedeisende verandering neemt de ouder rechtstreeks contact op met school. Dit portaal wordt niet voortdurend bewaakt. Een browserpush zou geen gegarandeerde medische melding zijn; de module verstuurt geen medische pushberichten.

Een wijziging of intrekking van een bestaande afspraak is ook een voorstel. De eerdere gegevens blijven staan totdat de school de wijziging heeft afgehandeld. De eind- en controledatum krijgen een zichtbare waarschuwing wanneer die zijn bereikt. Neem dan opnieuw contact op; de software beoordeelt niet wat medisch nodig is.

## School en leraren

De beheerder schakelt per medewerker medische inzage, voorstellen en afhandelen afzonderlijk in via **School inrichten → Medewerkers en rechten**. De medewerker heeft ook profielinzage en een eigen groepskoppeling nodig. Een invaller kan de noodzakelijke groepskoppeling en rechten gericht krijgen; trek die in wanneer de taak eindigt. Geen algemene toegang voor alle medewerkers. De technische beheerder kan opgeslagen gegevens technisch benaderen en moet door school vertrouwd worden.

Onder **Gezondheid: doornemen** staan alleen openstaande meldingen voor toegankelijke leerlingen. Bekijk de oorspronkelijke en voorgestelde gegevens. Kies overnemen of afwijzen, licht de afhandeling toe en leg afzonderlijk vast of er alleen informatie ontvangen is, een uitvoeringsafspraak bevestigd is, of geen uitvoering is afgesproken. Een ouderverzoek verplicht of machtigt een medewerker niet automatisch tot een medische handeling. Volg het schoolprotocol. De software beoordeelt geen diagnose.

Na een andere overgenomen wijziging kan een oud voorstel niet alsnog over de actuele gegevens worden geschreven. Wijs het achterhaalde voorstel met uitleg af en dien indien nodig een nieuw, actueel voorstel in. Een reeds afgehandeld formulier opnieuw versturen verwerkt de wijziging niet dubbel.

## Beveiliging en historie

Ouders zien alleen gekoppelde actieve kinderen; medewerkers alleen leerlingen binnen hun toegangsgrenzen. Na intrekken van een koppeling wordt de volgende aanvraag opnieuw gecontroleerd. De medische pagina's krijgen `private, no-store`, geen referrer en geen offline cache. Algemene profielen, klaslijsten, berichtzoekfuncties en gewone push bevatten deze medische inhoud niet. Er is geen download- of exportfunctie voor de medische module in deze versie.

Bekijken, voorstellen, afhandelen en bekijken van de historie worden afzonderlijk geregistreerd. De inzagelog bevat actor, tijd en handeling, geen medische inhoud. De beheerder bekijkt deze per kind. Historische wijzigingsinhoud blijft onder dezelfde toegangsgrenzen; dit is geen openbaar activiteitenoverzicht.

## Upgrade en bewaarbeleid

Bij de upgrade worden bestaande niet-lege medische velden als nog te controleren voorstel overgenomen. Het oorspronkelijke veld blijft intact en is alleen via een afzonderlijke, geregistreerde beheerderpagina te bekijken. De algemene technische leerlinginvoer toont dit veld niet meer. Controleer oude gegevens op noodzaak en actualiteit voordat ze worden overgenomen.

Leg bewaartermijnen vast. Onderstaand voorbeeld gebruikt voorbeeldtermijnen, geen wettelijk voorgeschreven termijnen. Kies zelf een school-id en termijnen volgens het vastgestelde beleid. Standaard wordt alleen geteld:

```bash
docker compose exec web python manage.py prune_medical_history --school-id 1 --audit-days 180 --history-days 365
```

Met `--apply` worden oude inzageregels verwijderd en oude afgehandelde wijzigingsinhoud leeggemaakt. Actuele gegevens, open voorstellen en de laatst overgenomen afhandeling blijven behouden. Met `--clear-reviewed-legacy` kunnen oorspronkelijke velden worden opgeschoond nadat de geïmporteerde voorstellen zijn afgehandeld. Voer dit eerst zonder `--apply` uit. Het commando geldt uitsluitend voor de gekozen school. Het verwijdert geen actuele of ingetrokken dossierrecords; vertrek van een leerling en volledige verwijdering vragen een afzonderlijke bewaarbeoordeling. Beheer back-ups en eerder gemaakte kopieën apart. Plan de opdracht alleen in nadat het schoolbeleid is vastgesteld.

Deze module kent geen medische bijlagen, toedieningsregistratie, dosisberekening, spoedbewaking of automatische medicatieherinnering.
