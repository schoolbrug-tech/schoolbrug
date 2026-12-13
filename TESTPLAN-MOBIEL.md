# Testplan pc, iPhone en Android

## Aanvullende acceptatie v0.175

- Open bij ieder gekoppeld kind de juiste tabs; controleer dat andere kinderen en uitgeschakelde onderdelen niet toegankelijk zijn.
- Markeer alles gelezen en controleer dat een gevraagde ontvangstbevestiging en een onbeantwoord formulier open blijven.
- Plaats en verwijder een bedankje. Open een lange mededeling en controleer datumverdelers en bijlagen in een gesprek.
- Download een kleine gefilterde ZIP uit de bibliotheek. Controleer inhoud en privacy; trek een koppeling in en herhaal de download.
- Wijzig alleen de eigen accountfoto. Controleer dat een ouder geen leerlingfoto kan aanpassen.
- Zet persoonlijke herinneringen bewust aan, controleer apparaatpush en stiltemodus, zet ze daarna weer uit als ze niet gewenst zijn.
- Stel op een fictief account een app-pincode in, wacht de inactiviteitstijd af en controleer een tweede sessie en directe privédownload. Test herstel met het wachtwoord. Reeds geopende tekst wordt niet automatisch verborgen.
- Stuur uitsluitend anonieme testfeedback naar school. Dien een fictief accountverzoek in en controleer de afzonderlijke schoolbeoordeling.
- Alleen met eigen schoolproviderregistratie: Google/Microsoft-aanmelding voor een vooraf gecontroleerd gekoppeld account, afwijzing van een onbekend account en behoud van verplichte e-mailcodes.


Gebruik uitsluitend fictieve leerlingen/ouders. Een localhost-link op de pc verwijst op een telefoon naar de telefoon zelf. Voor toestellen is een bereikbaar adres van de pc/server nodig, met passend ALLOWED_HOSTS, netwerktoegang en voor PWA/push vertrouwd HTTPS. Een gewone HTTP-link op het wifi-netwerk bewijst geen pushwerking. Er is nog geen publieke tunnel of internetpoort geopend.

## Pc: voor iedere release

1. Nieuwe installatie uit schone broncode, vastgelegde afhankelijkheden, migrate, demo alleen met DEBUG=1.
2. Tests op SQLite en PostgreSQL, migratiecontrole, productiecontrole en Docker-build.
3. Beheerder registreert twee verzorgers voor één kind; één verzorger heeft ook een tweede kind. Activatie en eigen wachtwoord. Geen inzage via een geraden kind-id.
4. Aanmelden met gebruikersnaam en unieke e-mail. Extra code uit testmail: juiste/foute/verlopen code, vijf pogingen, hergebruik, tweede browser, wachtwoordwijziging en mailstoring. Code geldt pas na wachtwoord. De eerste automatische tests gebruiken opgevangen testmail; echte aflevering vereist afzonderlijke SMTP-test.
5. Leraar publiceert drie weken beschikbaarheid. Ouders boeken verschillende vrije tijden, gelijktijdige boeking, overlap, annuleren en opnieuw boeken.
6. Ouderchat zonder leraar: toevoegen, verlaten, school verwijdert/herstelt deelname, kindontkoppeling en nieuw schooljaar met lege nieuwe geschiedenis. Technische beheerder is geen gewone gespreksdeelnemer.
7. Algemene/klas/persoonlijke berichten en bestanden; ongelezenstatus, archiveren, dempen en intrekken van toegang.
8. Back-up en herstel in een andere lege testinstallatie, inclusief foto/PDF en ouderkoppelingen.

## Op de eigen iPhone en Android: nog niet uitgevoerd

Noteer toestel, OS-versie, browser en uitslag per test. Gebruik iPhone/Safari en Android/Chrome als eerste combinatie; breid later uit.

| Test | Verwachte uitkomst |
|---|---|
| Mobiele weergave/rotatie/toetsenbord | Tekst en knoppen blijven bereikbaar, geen ongewenste horizontale pagina-overloop |
| Activatie en e-mailcode | Ouders kunnen tussen mail en SchoolBrug wisselen en veilig afronden |
| Toevoegen aan beginscherm/PWA starten | Juiste schoolinterface en aanmeldstatus |
| Push met app open, op achtergrond, gesloten en scherm vergrendeld | Eén melding en doorklik naar het juiste toegankelijke bericht |
| Push weigeren/intrekken, dempen en rusttijden | Geen onterechte melding; berichten blijven in de app bereikbaar |
| Twee ouders op twee toestellen | Eigen gesprekken en juiste kind-/klasafscherming |
| Uitloggen, ander account, abonnement op hetzelfde toestel | Geen privébericht van het vorige account |
| Foto uit camera en bibliotheek | JPEG/PNG werkt en wordt herschreven; HEIC heeft nog geen conversie |
| Video uit camera en bibliotheek | MP4/WebM binnen limiet; iPhone MOV en codecverschillen zijn nog een bekende beperking |
| Slechte wifi, offline, hervatten/dubbel tikken | Begrijpelijke foutmelding; geen onbedoelde dubbele mutatie |
| Gesprek boeken en annuleren | Directe bezetting, geen dubbele plaats |
| Jaarlijkse ouderchat | Geen lerareninzage of toegang tot een ander schooljaar |
| Schermlezer/tekstvergroting | Formulieren en meldingen zijn begrijpelijk bedienbaar |

Vul werkelijke resultaten in; automatische backendtests, een desktopbrowser en schermafmetingen tellen niet als uitgevoerde fysieke toesteltests. Voor echte telefoontests moet de gebruiker de toestellen beschikbaar maken en eventuele installatie/toestemming zelf uitvoeren. Gebruiksklaar is pas een conclusie ná deze acceptatie, niet de naam van een ZIP-bestand.

## Nieuwe communicatiegevallen

Test op beide telefoons: leerlinglijst uitsluitend als leraar, bericht aan één ouder en aan beide verzorgers; urgent label; bericht openen zonder automatisch bevestigen; expliciete bevestiging; alleen ontbrekende bevestigers herinneren; poll/formulier invullen, wijzigen en sluiten; verschillende antwoorden bij twee verzorgers; herinnering annuleren na antwoord; CSV uitsluitend als bevoegde medewerker. Ook de knop Vraag toevoegen, meerdere keuzes, lange tekst en schermtoetsenbord moeten fysiek/visueel worden gecontroleerd. De nieuwe schermen zijn nog niet op fysieke toestellen getest.


## Maandkalender — 11 december 2026

Agenda opent standaard met Lijst · alle datums. De tweede optie Maandkalender toont maandag–zondag, gekleurde kaders en aantallen op dagen met afspraken. Kies een datum voor de dagagenda, Hele maand voor alle afspraken in die maand, of Lijst · alle datums voor de bestaande lijst. Pijlen, Deze maand en de maandkiezer helpen navigeren. Meerdaagse items gebruiken exclusieve einddatums zoals iCalendar; de getoonde einddatum van een hele-dagperiode is inclusief. Bestaande rechten op school, groep en eigen oudergesprekken blijven gelden. Op mobiel staan aantallen in de vakjes en details eronder; op grotere schermen ook korte titels.

Test als ouder en leraar: maand wisselen, gemarkeerde datum kiezen, lege dag kiezen, jaarwisseling en lijstweergave. Controleer dat een ouder geen activiteiten of gesprekken van andere klassen/ouders ziet. Controleer op de echte iPhone en Android dat de maandkiezer, aanraken van een datum en schermrotatie goed werken.


Interfacefeedback verwerkt: Poll / formulier maken heeft een lijnicoon in dezelfde stijl als de andere acties. In een klas staan leerlingnamen als gesloten uitklapregels; open de naam om het leerlingprofiel en de berichtopties voor gekoppelde ouders/verzorgers te zien. De bestaande rechten blijven gelden. Vertalen is uitgesteld en zowel in de berichtweergave als bij directe vertaalaanvragen uitgeschakeld.


## Leesstatus en navigatiebadges

Berichten heeft een badge met het aantal ongelezen gesprekken; de lijst zelf krijgt een roze achtergrond, accentlijn en label Ongelezen. Alleen het openen van een gesprek wist de eigen leesstatus; een nieuw bericht maakt het opnieuw ongelezen. Agenda toont het aantal nog niet bekeken nieuwe/gewijzigde items. Het openen van de agendalijst markeert de getoonde items als bekeken; een maand of dag markeert alleen de daar getoonde afspraken. Een privé-iCal-synchronisatie wist geen badges. De status wordt per account op de server opgeslagen en geldt op laptop en telefoon. Badges worden bij het laden van een pagina bijgewerkt. Dit is los van een vereiste ontvangstbevestiging.


## Schoolinformatie

In de navigatie staat Schoolinformatie (op mobiel: School), voor ouders en medewerkers van de eigen school. De tabs Algemeen, Openingstijden en Contact tonen de gegevens van school. De schoolbeheerder kiest Gegevens bewerken om schoolnaam, logo, algemene informatie, openingstijden, adres, postcode, plaats, contact-e-mail, telefoon en website te wijzigen. Schoolinformatie bewerken staat ook op het beheerdersdashboard. Openingstijden zijn vrije tekst, bijvoorbeeld een regel per weekdag; dit verandert geen agenda of beschikbaarheidsrooster.

Het logo verschijnt naast de schoolnaam rechtsboven en op de schoolpagina. Het groene schoolicoon blijft op de desktop staan. Logo’s zijn JPEG/PNG, maximaal 2 MB; ze worden verkleind, zonder metadata opgeslagen en alleen aan aangemelde accounts van de eigen school getoond. Ouders en leraren kunnen de schoolgegevens niet wijzigen. Er is nog geen echt schoollogo of contactinformatie ingevuld door deze wijziging.

Test als beheerder invullen/wijzigen/verwijderen van het logo en de gegevens. Controleer daarna als ouder alle drie tabs op pc, iPhone en Android. Controleer ook een nieuwe/gewijzigde afspraak: badge zichtbaar, agenda openen, badge weg, op een tweede toestel ook weg na verversen. Open een ongelezen gesprek en controleer de kleurwisseling; een nieuw antwoord moet het opnieuw ongelezen maken.


## Installatiehulp voor ouders

Deel de link /installeren/ van je eigen SchoolBrug-adres. Deze pagina werkt ook vóór aanmelden, herkent het toestel en biedt een installatieknop wanneer de browser een echte installatieprompt beschikbaar stelt. De ouder moet zelf bevestigen. Op iPhone/iPad blijven de stappen via Safari, Deel en Zet op beginscherm nodig; een website kan geen icoon zonder die toestemming installeren. Menu’s en prompts kunnen per browser verschillen. De ouder kan de instructies voor een ander toestel handmatig kiezen. App installeren staat in Snel naar en SchoolBrug op je telefoon onderaan de pagina.

Een beheerde schoolomgeving heeft een normaal vertrouwd HTTPS-certificaat nodig. De tijdelijke lokale test-CA en de handmatige certificaatinstallatie horen niet bij de uiteindelijke ouderregistratie. De PWA is nog geen App Store-/Play Store-app. Native installatie op de twee echte telefoons en daadwerkelijke aflevering van push blijven apart te bevestigen.
