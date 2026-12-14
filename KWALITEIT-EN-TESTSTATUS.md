# SchoolBrug — kwaliteit en teststatus

## v0.176 — 14 december 2026

- Volledige PostgreSQL-reeks: 333 tests gevonden, 331 geslaagd, twee Git-integratietests overgeslagen in de appcontainer. Na gerichte randgevalcorrecties is de groepmodule opnieuw op beide databases gecontroleerd, inclusief gelijktijdige verplaatsingen in PostgreSQL.
- Controle op natuurlijke sortering in query, dashboard, menu en medewerkerkeuzes; handmatige rang, naamscorrecties, schoolgrenzen, leraarkoppelingen, verouderde formulieren, archiefblokkade en behoud van kind-/ouder-/dossiergegevens.
- Verplaatsen vereist een getekend, aan beheerder/school gebonden controlevoorbeeld van maximaal 15 minuten. Twee gelijktijdige bevestigingen leiden tot één verplaatsing en één correctieregistratie; de tweede wordt geweigerd.
- Migratie van bestaande groepen getest op een tijdelijke fictieve PostgreSQL-database: natuurlijke sleutels gevuld en bestaande medische gegevens, contacten, koppelingen en berichten behouden.
- Browser: numerieke menuvolgorde, bewerkformulier en verplaatsvoorbeeld gecontroleerd. De wachtwoordherstellink heeft 24 pixels afstand onder Inloggen en een klikhoogte van 44 pixels. De onderzochte donkere groepslink heeft bij hover contrast circa 11,29:1; dit is geen volledige toegankelijkheidsaudit.
- Alleen fictieve gegevens in de geïsoleerde preview gewijzigd. Werkelijke lokale leerlingindelingen worden niet automatisch aangepast.


## v0.175 — 13 december 2026

- PostgreSQL: volledige reeks met 317 gevonden tests, 315 geslaagd en twee Git-integratietests overgeslagen in de applicatiecontainer. Na één extra aanmeldgrens en kleine weergavecorrecties zijn 28 gerichte PostgreSQL-tests geslaagd; de uiteindelijke reeks bevat 318 tests.
- Windows/SQLite: 318 gevonden tests, 312 geslaagd en zes overgeslagen (vier PostgreSQL-concurrentietests en twee Git-integratietests). Alle tien Git-updatertests zijn afzonderlijk met expliciet Git-pad geslaagd, inclusief beide echte Git-integratietests.
- Nieuwe controles omvatten bulk-leesstatus zonder ontvangstbevestiging, bedankjes, ZIP-toegang/grootte/padnamen, opt-in herinneringen, foto-metadata, PIN-vergrendeling/herstel/begrenzing, schoolgebonden feedback en accountverzoeken, OIDC-state/PKCE/signatuur/claims/gekoppelde identiteit en behoud van verplichte e-mailcodes.
- Echte HTTP-proef met CSRF: hulppagina’s, feedback, bedankjes, bulk-lezen, ZIP-download, vergrendeling van een tweede sessie en herstel met wachtwoord. Uitsluitend fictieve previewaccounts; geen nieuwe PIN of externe provider op echte lokale gebruikers ingesteld.
- Upgrade van v0.17 naar v0.175 op een tijdelijke PostgreSQL-database: gezondheid, noodcontacten, ouder-kindkoppelingen, berichten en voorkeuren behouden; nieuwe opties standaard uit, geen externe identiteiten afgeleid.
- Browser: desktop 1280 × 1000 en mobiel 390 × 844; kindtabs, weergavekeuze, wachtwoord tonen/verbergen, bulk-lezen met open ontvangstbevestiging en bedankknop gecontroleerd. README-afbeeldingen zijn nieuwe fictieve v0.175-screenshots.
- Documentatie gebouwd; relatieve links en screenshots gecontroleerd. Publicatiecontrole zoekt naar bekende lokale identiteitsgegevens, geheime sleutels en ongewenste productverwijzingen. Dit bewijst geen volledige anonimiteit tegenover GitHub zelf.
- Google/Microsoft-protocol met ondertekende fictieve tokens getest; echte provideracceptatie vereist schoolcredentials. Fysieke iPhone/Android-push, echte SMTP-aflevering, onafhankelijke beveiligingsreview en volledige toegankelijkheid blijven praktijkacceptatiepunten.


## Doel van de controles

Controleer de eigen producteisen: bevoegde communicatie, juiste ouder-kindkoppelingen, privacy van bestanden, betrouwbare boekingen, leesstatus en zelfstandig beheer.

## Vastgelegde controlebasis

Een eerdere regressiereeks bevatte 168 geslaagde PostgreSQL-tests; zie de recentere versiecontroles hieronder. Daarmee zijn onder meer school-/groepsgrenzen, invoercontrole, gelijktijdige capaciteit, leesstatus, schoolinformatie en logo-upload gecontroleerd. De gewijzigde broncode moet bij iedere volgende oplevering opnieuw passend worden gecontroleerd.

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

## Uitbreiding na v0.10: kinddossier en Git-installatiehulp

227 PostgreSQL-tests geslaagd; SQLite 223 geslaagd en vier overgeslagen. De 19 dossiertests controleren eigen-kindinzage, andere kinderen in dezelfde klas, andere groepen/scholen, opt-in lerarenrechten, ouder-schrijfrestricties, directe downloads na ingetrokken koppelingen, veilige fotoverwerking, bestandslimieten, het intrekken/herstellen en klasinvoer met controlevoorbeeld en herhaalde POSTs. Vijf tests controleren de installatiehulp en het behouden van bestaande configuratie. Twee extra tests dekken de installatielink op de loginpagina.

In een afzonderlijke fictieve Gunicorn/PostgreSQL-preview zijn echte HTTP-formulieren gebruikt voor een leraarresultaat en PDF-upload, gevolgd door ouderinzage/download en geweigerde ouder-wijziging. De installatiehulp is op Windows met Linux-containers volledig gestart tegen een geïsoleerde niet-publieke teststack, zonder demoaccounts, met eigen willekeurige .env en behoud bij opnieuw uitvoeren; testcontainers zijn gestopt. Een publiek schooldomein/HTTPS, echte SMTP/push en een fysieke macOS-installatie zijn daarmee niet bewezen. De gepubliceerde v0.10-tag en release zijn niet gewijzigd.

## v0.15 — 12 december 2026

237 PostgreSQL-tests geslaagd; SQLite 233 geslaagd en vier PostgreSQL-specifieke concurrencytests overgeslagen. De echte Git-integratietests vragen Git op de testhost; ze zijn op Windows en in de Linux-testcontainer uitgevoerd. Ze isoleren globale Git-configuratie van de testhost. De applicatiecontainer zelf heeft geen Git nodig.

De volledige installatie-updater is afzonderlijk beproefd: de oorspronkelijke v0.10-release draaide met een fictieve school, leerling, ouderkoppeling en privé-PDF; de nieuwe installer maakte een back-up, migreerde naar v0.15 en behield deze gegevens en .env. De nieuwe resultatentabel werkte. De back-up is teruggezet in een andere lege PostgreSQL-database. Een tweede run sloeg bijwerken over, veranderde geen container-ID en maakte geen tweede back-up. De teststack was niet publiek bereikbaar en is daarna gestopt.

De automatische broncode-update gebruikt uitsluitend gepubliceerde genummerde projectreleases, inclusief pilots, en weigert lokale wijzigingen en een niet-voorwaartse update. --install-tools is een bewuste optie: pakketbeheer, OS-rechten, Docker Desktop/virtualisatie en eventuele bevestigingen kunnen nog nodig zijn. De pakketinstallaties zijn niet op alle fysieke Windows/macOS/Linux-systemen uitgevoerd; de bestaande hulpmiddelen werden op de test-pc correct overgeslagen. Geen publieke DNS/HTTPS, echte SMTP/push, volledige AVG-beoordeling of productiegeschiktheid wordt door deze tests bewezen.

De v0.15-screenshots zijn van echte browserpagina's met uitsluitend fictieve gegevens. Het mobiele beeld toont de ouderinzage van het eigen kinddossier, zonder schrijfknoppen. Privacy- en documentatielinkcontrole worden vóór publicatie op de definitieve bestanden uitgevoerd.


## v0.16 — 13 december 2026

Volledige PostgreSQL-suite: 269 ontdekt, 267 geslaagd, twee Git-integratietests overgeslagen omdat de applicatiecontainer geen Git bevat. De tien Git-updatertests zijn afzonderlijk op Windows geslaagd, inclusief die twee integratietests.

Gecontroleerd: eigen kind/groep/school, ingetrokken ouderkoppeling, afzonderlijke medische rechten, ouder kan niet namens school afhandelen, bron en ontvangst, dubbele formulieren, afwijzen/intrekken, verouderde voorstellen, twee gelijktijdige reviewers op PostgreSQL, afgeschermde historie, inzageregistratie en expliciete bewaartermijnen met controlemodus. De medische module maakt geen gewone berichten of pushmeldingen aan. Het algemene technische leerlingformulier toont het oude medische veld niet.

De complete oudervoorstel–leraarafhandeling–ouderinzage is via echte HTTP-formulieren beproefd in de geïsoleerde demo-omgeving. De medische overzichts- en invoerpagina zijn in de browser op desktop en 390 × 844 bekeken. Dit is geen fysieke iOS-/Android-acceptatietest.

Een tijdelijke PostgreSQL-database is eerst naar het v0.15-schema gebracht, gevuld met uitsluitend fictieve leerling-, verzorger- en gezondheidsgegevens en daarna naar v0.16 gemigreerd. Oorspronkelijke medische waarden en de ouder-kindkoppeling bleven behouden; er ontstond één openstaand voorstel. Herhaald migreren maakte geen duplicaat. De tijdelijke database is daarna opgeruimd.

Geen bewijs van juridische certificering, medische geschiktheid, echte medicatieverstrekking of gegarandeerde meldingsbezorging. Er is geen medicatiealarm, doseringsberekening of toedieningsregistratie in deze release.


## v0.17 — 13 december 2026

De volledige PostgreSQL-regressiesuite bevatte 295 tests: 293 geslaagd, twee Git-tests overgeslagen in de applicatiecontainer. De Git-updatertests zijn afzonderlijk op Windows geslaagd. Daarna is de complete v0.17-functiereeks van 27 tests op PostgreSQL uitgevoerd, inclusief de aanvullende gecontroleerde historische koppeling.

De nieuwe controles behandelen noodcontacten zonder accounttoegang, afgeschermde wijzigingen, expliciete deelnemers, zoekgrenzen, versieconflicten, bevestigingen vóór correcties, hercontrole bij downloads, categorische/groepsmeldingen, thema-invoer, weeknavigatie, meergroepsactiviteiten en gelijktijdige RSVP-capaciteit. Het schooljaararchief blijft alleen-lezen en verleent geen medische toegang; latere ouders krijgen geen oude gesprekken en ingetrokken koppelingen/grants beëindigen toegang.

Tien gebruikersroutes zijn met echte HTTP-formulieren in de geïsoleerde demo beproefd: noodcontact, wijzigingenoverzicht, kindgesprek, activiteit, RSVP, bibliotheek, zoeken, correctie, jaarafsluiting en weekagenda. De upgrade van v0.16 is in een tijdelijke PostgreSQL-database gecontroleerd op behoud van medische en contactgegevens, ouderkoppelingen en veilige standaardvoorkeuren; ontbrekende historische toegang wordt niet automatisch ingevuld.

Het kindportaal, noodcontacten, meldingsinstellingen, donker en hoog contrast zijn in de browser bekeken, inclusief 390 × 844. De donkere labels en de uitlijning van de kindkeuze zijn daarop verbeterd. Geen volledige WCAG-audit of fysieke mobiele acceptatietest uitgevoerd.
