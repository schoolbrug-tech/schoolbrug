# SchoolBrug — kwaliteit en teststatus

## Doel van de controles

Controleer de eigen producteisen: bevoegde communicatie, juiste ouder-kindkoppelingen, privacy van bestanden, betrouwbare boekingen, leesstatus en zelfstandig beheer.

## Vastgelegde controlebasis

De laatst uitgevoerde volledige regressiereeks bevatte 168 geslaagde PostgreSQL-tests. Daarmee zijn onder meer school-/groepsgrenzen, invoercontrole, gelijktijdige capaciteit, leesstatus, schoolinformatie en logo-upload gecontroleerd. De gewijzigde broncode moet bij iedere volgende oplevering opnieuw passend worden gecontroleerd.

Aanvullend zijn productiecontainers, healthcheck, statische bestanden, HTTPS, back-up/herstel met fictieve gegevens en verschillende schermen op desktop- en telefoonbreedte gecontroleerd. De gebruiker heeft bereikbaarheid en aanmelden op iPhone en Android bevestigd. Dat bewijst nog niet alle mobiele gebruikspaden of daadwerkelijke pushaflevering.

## Beschikbare basis

School- en groepsberichten, persoonlijke gesprekken, bijlagen, absenties, activiteiten, afspraken, agenda, ouderregistratie, groepsrechten, klasouderchat, urgente ontvangstbevestigingen, gerichte herinneringen, polls/formulieren, schoolinformatie en optionele browserpush. De precieze stand en beperkingen staan in `PRODUCTSTATUS.md`.

## Zelfstandige werking

SchoolBrug beheert zelf leerlingen, groepen, ouderkoppelingen, afspraken en absenties. De basis vereist geen externe schooladministratie of betaalprovider. Gegevens worden niet automatisch naar een extern administratiesysteem doorgestuurd.

## Open acceptatiepunten

- Fysieke mobiele acceptatie, daadwerkelijke push en SMTP-aflevering.
- Volledige schooljaarovergang en historisch archief.
- Toestemmingen per gebruiksdoel, intrekken, bewaartermijnen en privacyverzoeken.
- Sterkere beheer-MFA en onafhankelijke beveiligingsreview.
- Toegankelijkheid, capaciteit en herstel op de beoogde schoolserver.
- Een daadwerkelijk gepubliceerde, gecontroleerde repository en onderhoudsproces.

De installatiehandleidingen staan in `docs/`. Dit project is een pilot en nog niet voor brede productie-uitrol goedgekeurd. Vertalen is uitgesteld. Betalingen zijn geen onderdeel van de communicatiebasis.
