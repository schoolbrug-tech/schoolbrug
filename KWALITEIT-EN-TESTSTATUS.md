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

## v0.10 — 12 december 2026

Browserwizard met serverautorisatie voor de eerste beheerder, e-mail als inlognaam, schooljaar/groepen, medewerkers met afzonderlijke rechten en groepskoppelingen, activatiemails voor leraren en geïmporteerde ouders en een ontvangstcontrole vóór verplichte e-mailcodes. Bestaande installaties kunnen niet opnieuw geclaimd worden. Eerste beheerder blijft de vertrouwde technische instantiebeheerder.

Verstreken of begonnen tijdvakken zijn niet boekbaar; de lijst filtert per week en berekent bezetting zonder query per tijdvak. Schoolbrede mededelingen bereiken ook actieve medewerkers. Een schoolbeheerder kan eigen-schoolformulieren en exports bekijken zonder algemene toegang tot privégesprekken te krijgen. Publicatie toont een ontvangersaantal. Bijlagen hebben herkenbare namen, werkelijke bestandstypen en groottes; opgeschoonde afbeeldingen worden als JPEG aangeboden. Deelnemers selecteren gebeurt met aankruisvakjes. De ongebruikte vertaalvoorkeur is verborgen. Nieuwe querybeperkingen behouden de controle op ingetrokken ouder-kindkoppelingen.

De pushzelftest kan alleen een generieke melding sturen naar een eigen geregistreerd apparaat. Dit levert geen bewijs van fysieke ontvangst; SMTP en push blijven op de echte schoolinrichting te verifiëren. Google/Microsoft-login, sms-login, passkeys, een compleet toestemmingsregister en automatische schooljaarovergang zijn niet toegevoegd.

Validatie v0.10 uitgevoerd op 12 december 2026: 201 PostgreSQL-tests geslaagd (40 seconden); SQLite 197 geslaagd en vier PostgreSQL-specifieke concurrencytests overgeslagen. Geen ontbrekende migraties. De lege geïsoleerde Gunicorn/PostgreSQL-installatie is via echte HTTP-formulieren ingericht: eenmalige sleutel, beheerdersaccount, e-mail/wachtwoord-login, schooljaar, groep en medewerker. Bestaande-schoolclaim geblokkeerd. In de echte browser zijn lerarenportaal, ouderportaal op 390 × 844 en de push-testknop zonder registratie gecontroleerd. De vijf mobiele navigatiedoelen waren circa 45,6 px hoog; op het ouderportaal geen horizontale documentoverflow. Dit is geen volledige toegankelijkheidsaudit of fysieke telefoonacceptatie.

Aanvullend uitgevoerd: de vernieuwde Compose-back-up van de afzonderlijke fictieve preview is teruggezet in een andere lege PostgreSQL-database; de bijbehorende privébijlage en SHA-256-controlesommen zijn gecontroleerd. De bestaande HTTPS-PWA is bijgewerkt zonder accounts/volumes te vervangen; aanmelding als bestaande beheerder en School inrichten geven 200. De documentatiesite bouwt met de GitHub Pages-tool en 58 lokale pagina-/assetlinks zijn gecontroleerd. De publicatiecontrole vond in 284 bron-/documentatiebestanden geen bekende lokale naam/paden/IP of tokenpatronen en geen verwijzingen naar vergelijkbare schoolpakketten. De twee screenshots bevatten geen EXIF. Dit is een controle op bekende patronen en publicatiebestanden, geen garantie van volledige anonimiteit.
