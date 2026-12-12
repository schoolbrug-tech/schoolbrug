# SchoolBrug beheren

Instellingen voor absenties door ouders en het wijzigen van privacyvoorkeuren staan bij de school in `/admin/`. Beheer gebruikers, roltoewijzingen, actieve leerlingen en verzorgers zorgvuldig. Leerkrachten zien in het portaal uitsluitend toegewezen groepen. Leiding en beheerders kunnen de hele eigen school overzien. De globale Django-beheeromgeving is uitsluitend voor vertrouwde instantiebeheerders.

Een verzorger ontkoppelen trekt de toegang tot kindgebonden berichten en documenten in. Zonder actieve kindkoppeling verdwijnen ook groeps- en schoolbrede berichten uit het ouderportaal. Bij vertrek kan de gebruiker daarnaast gedeactiveerd worden; bestaande sessies en kalenderfeeds krijgen dan geen toegang meer.

## Back-up

Voor de Compose-installatie, vanaf de projectmap:

```text
python deploy/backup.py /pad/naar/beveiligde-backups
```

Dit stopt de webcontainer tijdelijk, schrijft een PostgreSQL-dump in custom format en kopieert de privémedia. Alleen een volledig afgeronde back-up verliest de suffix `.incomplete`. De webcontainer wordt in een `finally`-blok weer gestart. Oude back-ups worden niet automatisch verwijderd. De pushworker schrijft alleen afleverstatus; het dumpbestand bevat een consistente PostgreSQL-snapshot. Bewaar ook de bijpassende broncodeversie en `.env` apart en beveiligd. Een back-up op dezelfde school-pc beschermt niet tegen verlies van die pc.

Voor een SQLite-demonstratie kan bij gestopte app de `db.sqlite3` samen met `media/` worden gekopieerd. Gebruik PostgreSQL voor gelijktijdige productiegebruikers.

## Herstel oefenen

Herstel eerst in een aparte, lege testinstallatie. Stop de test-webcontainer en eventuele test-pushworker. Kopieer `database.dump` naar de test-dbcontainer en gebruik `pg_restore -U schoolbrug -d schoolbrug --clean --if-exists /tmp/database.dump`. Herstel de map `media/` in het webvolume en zorg voor toegang door uid 10001. Gebruik de bijbehorende instellingen en code, voer migraties uit en controleer aanmelding, een berichtbijlage, ouderkoppelingen en een boeking. Start pas daarna de webcontainer. Deze instructie is geen bewijs dat een back-up van jouw school al is hersteld; dat moet op de echte inrichting geoefend worden.

## Onderhoud

Voer beveiligingsupdates eerst uit op een testkopie. Bekijk containerlogs, schijfruimte, certificaatvernieuwing en mislukte pushafleveringen. Afleveringen krijgen maximaal vijf pogingen; een storing mag niet worden verward met bevestigde ontvangst. `read_at` registreert openen, geen bewijs dat iemand de inhoud heeft begrepen.

`manage.py check --deploy` geeft bij de standaardinstellingen twee meldingen over HSTS voor alle subdomeinen en preload. Die worden bewust niet automatisch aangezet voor een schooldomein; ze vereisen een domeinbrede keuze. HTTPS, veilige cookies en HSTS voor de eigen host staan wel aan. Inlogpogingen en wachtwoordherstel worden in databasegestuurde tijdvensters begrensd. Er is een basis-auditlog voor ingelogde wijzigingsverzoeken, zonder berichtinhoud of medische toelichting. Dit is geen volledige versiehistorie van veldwijzigingen. Beheer-MFA, auditbewaartermijnen en een onafhankelijke veiligheidstoets zijn nog acceptatiepunten voor brede uitrol.

`/healthz/` controleert de databaseverbinding en toont uitsluitend een algemene status. De Compose-webcontainer heeft een bijbehorende healthcheck; de pushworker wacht op een gezonde webcontainer. Verlopen gehashte inlogbegrenzingsrecords kunnen worden opgeruimd met `docker compose exec web python manage.py prune_login_limits`. Plan dit binnen de eigen beheerprocedure.


## Nieuwe import-, profiel- en chatfuncties

Zie de actuele uitbreiding in `KWALITEIT-EN-TESTSTATUS.md` voor functie-vinkjes, vrijwillige klasouderchat, leerlingprofielen, ouderactivatie, Excel/CSV-import en handmatige ICS-import. Maak vóór migraties een geteste back-up. Voer na het installeren van de nieuwe vastgelegde afhankelijkheden `python manage.py migrate` uit. Controleer groepsinstellingen en medewerkersrechten voordat je de nieuwe functies openstelt.

## Registratie, jaarlijkse ouderchat en beschikbaarheid

Via Schoolportaal > Ouder registreren legt de school gecontroleerde ouder-kindkoppelingen vast en kan zij voor een nieuw account een persoonlijke activatielink ophalen. Het scherm verstuurt geen mail. Een geregistreerd nummer is een contactgegeven; SMS-login is niet ingebouwd. Via Groep > Deelnemers ouderchat beheren beheert leiding/beheer uitsluitend ouders van die klas. Leraren nemen niet deel. Ouders kunnen verlaten; door school verwijderde ouders kunnen zichzelf niet opnieuw toelaten.

Stel voor iedere klas een correct SchoolYear in, met start/einddatum. Een niet aan een jaar gekoppelde klas gebruikt alleen een uniek huidig schooljaar van dezelfde school. Jaarlijks wordt een apart gesprek geopend; de school blijft verantwoordelijk voor de nieuwe klasindeling en actuele ouderkoppelingen. Historische chats blijven opgeslagen maar afgeschermd. Stel hiervoor een bewaartermijn vast. Aan het einde van een schooljaar wordt geen kind automatisch naar een andere groep verplaatst.

Oudergesprekken plannen opent nu beschikbaarheid per week. Geef bijvoorbeeld `2027-W05, 2027-W06, 2027-W08`, dagen en tijden op. Maak voor verschillende beschikbaarheidspatronen afzonderlijke publicaties. Controleer het voorbeeld; publicatie houdt bestaande boekingen in stand.

## Optionele e-mailcode

Test SMTP eerst met een afzonderlijke testschool. Gebruik de mailinstellingen in `.env.example`, inclusief een geldig afzenderadres. Zet daarna bij School de optie Extra e-mailcode bij aanmelden vereist aan. Controleer vooraf dat alle gebruikers, ook de beheerder, een werkend geregistreerd adres hebben. Code: tien minuten, vijf pogingen. Er is geen SMS-provider nodig. Deze controle vervangt geen phishingbestendige MFA. Verloren mailboxen/adreswijzigingen vragen gecontroleerd herstel door school; laat ouders niet zelf hun kindkoppeling claimen.

De optie staat standaard uit om installaties zonder geteste mailserver niet onbruikbaar te maken. Bestaande sessies worden bij inschakelen opnieuw naar aanmelden gestuurd. Is SMTP verkeerd ingesteld, herstel dan via de lokale beheerconsole: zoek de bedoelde School op primaire sleutel, controleer naam en schakel uitsluitend voor die school login_email_code_required uit. Dit is een bewuste lokale herstelactie door de vertrouwde serverbeheerder, geen inlog-bypass in de webinterface. Sla een uitschakeling vast in het beheerlog en heractiveer na herstel van SMTP. De bestaande onderhoudsopdracht `prune_login_limits` ruimt ook verlopen codecontroles op.

## Groepsleerlingen en opvolging van berichten

Medewerkers met leerlinginzage zien bij Mijn groepen > eigen klas alle actieve leerlingen en de actieve gekoppelde verzorgers. Met persoonlijke communicatierechten kunnen zij vanuit de leerling aan één verzorger of alle gekoppelde verzorgers schrijven. Een ouder ziet deze klaslijst niet.

Bij Nieuw bericht kan de medewerker Urgent en/of expliciete ontvangstbevestiging aanvinken. Gebruik hiervoor een persoonlijk bericht, mededeling of nieuwsbrief. Openen is geen bevestiging. Ouders bevestigen zelf met de knop; dat betreft de oorspronkelijke mededeling. Via Bereik en ontvangstbevestigingen ziet de bevoegde medewerker de afzonderlijke statussen en kan hij/zij alleen nog niet bevestigde ouders herinneren.

Via Poll / formulier maakt de medewerker gerichte vragen voor een klas of (leiding/beheer) de hele school. Een poll heeft één keuze- of ja/nee-vraag; een formulier maximaal twintig vragen. Gebruik de knop Vraag toevoegen voor extra vragen. Per keuzevraag twee tot tien opties. Iedere verzorger antwoordt voor zichzelf, één inzending, tot sluiting wijzigbaar. Antwoorden zijn niet anoniem en worden niet aan andere ouders getoond. De medewerker ziet resultaten en kan CSV exporteren of eerder sluiten. Vragen/keuzes blijven na publicatie gelijk. Dit is geen volledige registratie van toestemming per gebruiksdoel.

Herinneren gebeurt handmatig. Alleen actieve, bevoegde ouders zonder bevestiging of formulierantwoord worden geselecteerd. Maximaal eenmaal per 24 uur per bericht en maximaal drie keer per ouder/bericht. De oorspronkelijke inhoud wordt niet opnieuw gepubliceerd voor iedereen. Dempen voorkomt push; dagelijkse stiltemodus stelt die uit. De app brengt het bericht weer onder de aandacht. Antwoord of bevestiging vóór verwerking annuleert de nog wachtende herinnering. Er is geen automatische e-mail/SMS-herinnering. Controleer de bestaande pushworker en configuratie om daadwerkelijke afleveringen te testen.

## Controles bij v0.10

- Beheerderinrichting: `/accounts/inrichten/`; eerste lege installatie: `begin_setup` en `/accounts/setup/`.
- PostgreSQL blijft de productiedatabase. Testinstellingen schakelen proxyvertrouwen expliciet uit; productie vertrouwt alleen de afgeschermde proxy die het echte client-IP als laatste X-Forwarded-For-element toevoegt.
- Nieuwe migraties: eenmalige installatieautorisatie en herkenbare bijlaggegevens. Maak vooraf een back-up; behoud de volumes en `.env`.
- Oude leerlingprofielfoto's worden na een geslaagde databasecommit uit de actieve opslag verwijderd als ze nergens meer als leerlingfoto worden gebruikt. Back-ups hebben een afzonderlijk bewaarbeleid; de wijziging wist geen historische back-ups.
- `deploy/back-up.sh` verwijst voortaan naar `deploy/backup.py`. Dit controleert het PostgreSQL-archiefformaat en schrijft SHA-256-controlesommen voor dump en media. Dit vervangt geen echte herstelproef. Oude back-ups worden niet automatisch verwijderd.
- Instellingen → Meldingen op dit apparaat → Testmelding sturen test uitsluitend het huidige, aangemelde apparaat. De melding bevat geen leerlinggegevens. Een geaccepteerde pushaanvraag bewijst geen ontvangst: controleer het fysieke toestel, ook wanneer de PWA gesloten is.
- Activatiemails en inlogcodes vereisen echte SMTP-bezorging. De lokale PWA-test gebruikt consolemail; die bewijst geen ontvangst in een mailbox. Schakel daar geen verplichte e-mailcodes in zonder eerst werkende SMTP in te richten.
- Stel bewaarbeleid en privacyprocessen afzonderlijk vast. Per-doeltoestemmingen, volledige jaarovergang, sterke beheer-MFA en onafhankelijke beveiligingsreview blijven open releasecriteria.

## v0.15: installatie en updates

Zie [Git-installatie](docs/nl/git-installatie.md) / [Git installation](docs/en/git-installation.md). De hulp controleert de nieuwste genummerde gepubliceerde release, inclusief pilots. Alleen ontbrekende hulpmiddelen worden met de expliciete optie --install-tools via pakketbeheer geïnstalleerd. Actuele gezonde installaties worden overgeslagen; wijzigingen worden vooraf geback-upt. Back-ups bevatten ook configuration.env: behandel de volledige back-up als geheim. Eigen broncodewijzigingen, downgrades en mislukte back-ups blokkeren een update. Bij migratiefouten is een bewuste herstelprocedure nodig. De code en dossiers van de school blijven behouden.
