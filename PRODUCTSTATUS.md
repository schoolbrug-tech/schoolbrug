# Productstatus en GitHub-acceptatie

SchoolBrug is een zelfstandige open-source pilot onder AGPL-3.0-only. De communicatiebasis vereist geen extern schooladministratieaccount of betaalprovider. De repo bevat een installatiepad, migraties, vastgelegde afhankelijkheden, broncodedownload, beheerinstructies en voorbereide CI. Dit is nog geen verklaring dat een willekeurige school direct veilig live kan.

## Beoordeling van ontbrekende functies

| Functie | Beoordeling | Werkelijke status |
|---|---|---|
| Formulieren/polls | Communicatiebasis | Toegevoegd: één/meerkeuze, ja/nee, tekst, sluitmoment, aanpassen tot sluiting, resultaten en CSV. Eén inzending per verzorger; niet anoniem. Maximaal twintig vragen. |
| Urgente berichten | Communicatiebasis | Toegevoegd: urgente markering, expliciete ontvangstbevestiging, apart geopend/bevestigd-overzicht. Push gebruikt de bestaande dienst en voorkeuren. |
| Herinneringen | Communicatiebasis | Toegevoegd: handmatig uitsluitend aan niet-bevestigers of formulierontvangers zonder antwoord. Maximaal eenmaal per 24 uur en driemaal per ouder/bericht; rusttijden/dempen blijven gelden. Geen automatische e-mail-/SMS-campagne. |
| Toestemming per doel | Hoort erbij: intern klasbeeld, schoolsite, externe publicatie afzonderlijk, intrekken/historie | Nog niet volledig gebouwd; bestaande globale voorkeuren en uploadcontrole zijn onvoldoende |
| Gespreksweken | Hoort erbij | Nu beschikbaar: weken/dagen/tijden/duur/pauze, controle en publicatie |
| Ouderchat per schooljaar | Hoort erbij, zonder leraar | Nu beschikbaar bij ingericht schooljaar en actuele ouder-kindkoppeling |
| Ouders registreren | Hoort erbij | Nu beschikbaar: schoolcontrole, expliciete kindkoppeling en persoonlijke activatielink |
| Extra e-mailcode | Optioneel extra obstakel na wachtwoord | Nu beschikbaar, standaard uit, SMTP moet eerst getest worden; geen phishingbestendige MFA |
| Microsoft-/Google-login | Optioneel gemak, nooit verplicht voor ouders | v0.175: codeflow met PKCE en vooraf door school gekoppeld issuer/subject; standaard uit. Echte schoolprovideracceptatie nog vereist. |
| Externe administratieconnectors | Geen voorwaarde voor dit zelfstandige pakket | Niet gebouwd; geen onderdeel van de communicatiebasis |


## Criteria voordat we dit gebruiksklaar noemen

- Bovenstaande kernfuncties en complete schooljaarovergang afronden.
- Automatische checks op SQLite/PostgreSQL in de daadwerkelijk gepubliceerde GitHub-repo laten slagen.
- Op een schone pc/server installatie, migratie, upgrade en herstel met privébijlagen oefenen.
- Werkelijke SMTP, HTTPS en meldingen instellen; aflevering op iPhone en Android aantonen.
- Bewaarbeleid, privacyverzoeken, toegangscontrole, beheer-MFA en onafhankelijke beveiligingsreview afronden.
- Mobiele acceptatie en toegankelijkheid aantoonbaar testen. Zie TESTPLAN-MOBIEL.md.
- Bij publicatie alleen broncode en fictieve voorbeelden, geen leerlinggegevens, configuratiegeheimen, activatielinks, codes of uploads.

E-mail-/SMS-codes zijn geen phishingbestendige authenticatie. [NIST accepteert e-mail niet als out-of-band authenticatie binnen zijn assurance-eisen](https://pages.nist.gov/800-63-4/sp800-63b.html). [NCSC adviseert phishingbestendige methoden zoals passkeys](https://www.ncsc.nl/identiteits-en-toegangsbeheer/hoe-organiseer-ik-identiteit-en-toegang). Sterkere authenticatie blijft een apart acceptatiepunt; een extra e-mailcode is daarvoor geen certificering.

## Prioriteit na de communicatie-uitbreiding — 11 december 2026

1. Toestemmingen per gebruiksdoel, intrekken, historie en bewaartermijnen. Een formulierantwoord of ontvangstbevestiging is geen compleet toestemmingsregister.
2. Volledige schooljaarovergang, gecontroleerde instroom/uitstroom en historisch archief.
3. Echte pc/iOS/Android-acceptatie met vertrouwd HTTPS, werkelijke push en SMTP. Beheer-MFA, privacyverzoeken en onafhankelijke beveiligingsreview blijven releasecriteria.
4. Verdere automatisering van herinneringen en toegankelijkheid/bedieningsgemak, op basis van de pilot.
5. Microsoft-/Google-login als optionele uitbreiding.

Bij Mijn groepen > eigen klas staan nu de actieve leerlingen en hun actieve gekoppelde verzorgers, met een profielknop, bericht aan alle gekoppelde verzorgers en bericht aan één verzorger. Dit vraagt de bestaande rechten voor leerlinginzage en persoonlijke communicatie. Ouders krijgen deze klaslijst niet te zien.

De nieuwe communicatie is achtereenvolgens getest: twaalf gerichte tests voor contact/urgentie/herinneringen, veertien voor polls/formulieren en twee aanvullende PostgreSQL-tests voor gelijktijdigheid. Totale reeks: 156 PostgreSQL-tests geslaagd; SQLite 152 geslaagd en vier PostgreSQL-specifieke tests overgeslagen. Dit bewijst geen pushaflevering op een fysieke telefoon of uitgevoerde visuele browsercontrole van deze nieuwe schermen.


## Maandkalender — 11 december 2026

Agenda opent standaard met Lijst · alle datums. De tweede optie Maandkalender toont maandag–zondag, gekleurde kaders en aantallen op dagen met afspraken. Kies een datum voor de dagagenda, Hele maand voor alle afspraken in die maand, of Lijst · alle datums voor de bestaande lijst. Pijlen, Deze maand en de maandkiezer helpen navigeren. Meerdaagse items gebruiken exclusieve einddatums zoals iCalendar; de getoonde einddatum van een hele-dagperiode is inclusief. Bestaande rechten op school, groep en eigen oudergesprekken blijven gelden. Op mobiel staan aantallen in de vakjes en details eronder; op grotere schermen ook korte titels.


Interfacefeedback verwerkt: Poll / formulier maken heeft een lijnicoon in dezelfde stijl als de andere acties. In een klas staan leerlingnamen als gesloten uitklapregels; open de naam om het leerlingprofiel en de berichtopties voor gekoppelde ouders/verzorgers te zien. De bestaande rechten blijven gelden. Vertalen is uitgesteld en zowel in de berichtweergave als bij directe vertaalaanvragen uitgeschakeld.


## Leesstatus en navigatiebadges

Berichten heeft een badge met het aantal ongelezen gesprekken; de lijst zelf krijgt een roze achtergrond, accentlijn en label Ongelezen. Alleen het openen van een gesprek wist de eigen leesstatus; een nieuw bericht maakt het opnieuw ongelezen. Agenda toont het aantal nog niet bekeken nieuwe/gewijzigde items. Het openen van de agendalijst markeert de getoonde items als bekeken; een maand of dag markeert alleen de daar getoonde afspraken. Een privé-iCal-synchronisatie wist geen badges. De status wordt per account op de server opgeslagen en geldt op laptop en telefoon. Badges worden bij het laden van een pagina bijgewerkt. Dit is los van een vereiste ontvangstbevestiging.


## Schoolinformatie

In de navigatie staat Schoolinformatie (op mobiel: School), voor ouders en medewerkers van de eigen school. De tabs Algemeen, Openingstijden en Contact tonen de gegevens van school. De schoolbeheerder kiest Gegevens bewerken om schoolnaam, logo, algemene informatie, openingstijden, adres, postcode, plaats, contact-e-mail, telefoon en website te wijzigen. Schoolinformatie bewerken staat ook op het beheerdersdashboard. Openingstijden zijn vrije tekst, bijvoorbeeld een regel per weekdag; dit verandert geen agenda of beschikbaarheidsrooster.

Het logo verschijnt naast de schoolnaam rechtsboven en op de schoolpagina. Het groene schoolicoon blijft op de desktop staan. Logo’s zijn JPEG/PNG, maximaal 2 MB; ze worden verkleind, zonder metadata opgeslagen en alleen aan aangemelde accounts van de eigen school getoond. Ouders en leraren kunnen de schoolgegevens niet wijzigen. Er is nog geen echt schoollogo of contactinformatie ingevuld door deze wijziging.


## Installatiehulp voor ouders

Deel de link /installeren/ van je eigen SchoolBrug-adres. Deze pagina werkt ook vóór aanmelden, herkent het toestel en biedt een installatieknop wanneer de browser een echte installatieprompt beschikbaar stelt. De ouder moet zelf bevestigen. Op iPhone/iPad blijven de stappen via Safari, Deel en Zet op beginscherm nodig; een website kan geen icoon zonder die toestemming installeren. Menu’s en prompts kunnen per browser verschillen. De ouder kan de instructies voor een ander toestel handmatig kiezen. App installeren staat in Snel naar en SchoolBrug op je telefoon onderaan de pagina.

Een beheerde schoolomgeving heeft een normaal vertrouwd HTTPS-certificaat nodig. De tijdelijke lokale test-CA en de handmatige certificaatinstallatie horen niet bij de uiteindelijke ouderregistratie. De PWA is nog geen App Store-/Play Store-app. Native installatie op de twee echte telefoons en daadwerkelijke aflevering van push blijven apart te bevestigen.

## v0.10 — 12 december 2026

Browserwizard met serverautorisatie voor de eerste beheerder, e-mail als inlognaam, schooljaar/groepen, medewerkers met afzonderlijke rechten en groepskoppelingen, activatiemails voor leraren en geïmporteerde ouders en een ontvangstcontrole vóór verplichte e-mailcodes. Bestaande installaties kunnen niet opnieuw geclaimd worden. Eerste beheerder blijft de vertrouwde technische instantiebeheerder.

Verstreken of begonnen tijdvakken zijn niet boekbaar; de lijst filtert per week en berekent bezetting zonder query per tijdvak. Schoolbrede mededelingen bereiken ook actieve medewerkers. Een schoolbeheerder kan eigen-schoolformulieren en exports bekijken zonder algemene toegang tot privégesprekken te krijgen. Publicatie toont een ontvangersaantal. Bijlagen hebben herkenbare namen, werkelijke bestandstypen en groottes; opgeschoonde afbeeldingen worden als JPEG aangeboden. Deelnemers selecteren gebeurt met aankruisvakjes. De ongebruikte vertaalvoorkeur is verborgen. Nieuwe querybeperkingen behouden de controle op ingetrokken ouder-kindkoppelingen.

De pushzelftest kan alleen een generieke melding sturen naar een eigen geregistreerd apparaat. Dit levert geen bewijs van fysieke ontvangst; SMTP en push blijven op de echte schoolinrichting te verifiëren. Google/Microsoft-login, sms-login, passkeys, een compleet toestemmingsregister en automatische schooljaarovergang zijn niet toegevoegd.

## Kinddossier en installatiehulp — uitbreiding na v0.10

Zie [Kinddossier](docs/nl/kinddossier.md) voor resultaten, documenten/foto’s per kind en gecontroleerde klasinvoer. Ouders kunnen uitsluitend lezen/downloaden voor gekoppelde actieve kinderen. Leraren moeten naast profielinzage de nieuwe dossierrechten expliciet krijgen; die staan standaard uit. De beheerder beheert dossiers van de eigen school. Leiding krijgt deze functies niet automatisch. Ondersteund: PDF/JPEG/PNG tot 10 MB, optionele koppeling aan een resultaat van hetzelfde kind, intrekken/herstellen van zichtbaarheid. Geen automatische gemiddelden of volledige resultaatversiehistorie.

De [Git-installatiehulp](docs/nl/git-installatie.md) controleert Docker/Compose met Linux-containers en kan configuratie met unieke sleutels aanmaken en een installatie starten. Het script gebruikt geen demoaccounts, overschrijft geen bestaande .env en verandert geen netwerkregels. Echte DNS/HTTPS, SMTP/push en herstel blijven te controleren.

## v0.15: installatie en updates

Zie [Git-installatie](docs/nl/git-installatie.md) / [Git installation](docs/en/git-installation.md). De hulp controleert de nieuwste genummerde gepubliceerde release, inclusief pilots. Alleen ontbrekende hulpmiddelen worden met de expliciete optie --install-tools via pakketbeheer geïnstalleerd. Actuele gezonde installaties worden overgeslagen; wijzigingen worden vooraf geback-upt. Back-ups bevatten ook configuration.env: behandel de volledige back-up als geheim. Eigen broncodewijzigingen, downgrades en mislukte back-ups blokkeren een update. Bij migratiefouten is een bewuste herstelprocedure nodig. De code en dossiers van de school blijven behouden.


## v0.175 — gemak en accounts

Zie [Gemak, hulp en eigen account](docs/nl/gemak-v0175.md) voor de volledige actuele status. Alle lage-prioriteitsonderdelen uit de roadmap zijn verwerkt, inclusief optionele externe aanmelding en app-pincode. De protocoltests vervangen geen echte schoolprovider- of mobiele acceptatie. Accountsluiting is een beoordeeld verzoek, geen automatisch wissen van gedeelde schoolgegevens.
