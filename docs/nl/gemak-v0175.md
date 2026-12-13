---
layout: default
home: ../index.html
title: Gemak en accounts v0.175 — Nederlands
lang: nl
---
# Gemak, hulp en eigen account

## Eenvoudig uitgelegd

- **Alles gelezen:** in Berichten kun je alle gesprekken waar je toegang toe hebt als gelezen markeren. Een belangrijk bericht bevestigen of een formulier beantwoorden doe je nog steeds zelf.
- **Bedankt:** onder een mededeling kun je een bedankje plaatsen of weer intrekken. Dit is geen ontvangstbevestiging. Lange teksten op de groepspagina kun je openklappen.
- **Bestanden samen:** open een groep → Media en documenten. Kies eventueel een soort, periode of jaar en daarna Deze selectie als ZIP downloaden. Controleer de selectie. Bewaar foto's en documenten zorgvuldig.
- **Mijn eigen foto:** Instellingen → Mijn accountfoto. Dit verandert alleen je eigen accountfoto. Alleen bevoegde leraren en beheerders wijzigen leerlingfoto's.
- **Persoonlijke herinneringen:** standaard uit. Kies in Instellingen hoogstens eenmaal per uur of dag. Alleen nog relevante ongelezen berichten leiden tot een algemene pushherinnering. Meldingen moeten op het apparaat ingeschakeld zijn.
- **Appvergrendeling:** optioneel, onder Instellingen. Met je SchoolBrug-wachtwoord stel je een pincode van 5–8 cijfers en een periode van inactiviteit in. De instelling geldt voor al je sessies. Een vergeten code herstel je met je wachtwoord. Dit is geen tweede authenticatiefactor en vervangt geen apparaatvergrendeling. Al geopende tekst verdwijnt niet vanzelf van het scherm: bij het volgende serververzoek verschijnt de vergrendeling.
- **Hulp en wat is nieuw:** bevat uitleg, contact met school en een feedbackformulier. Feedback gaat alleen naar de eigen school. Voeg geen namen van kinderen, medische gegevens of wachtwoorden toe.
- **Account sluiten / verwijderen:** stuur een verzoek via Hulp. School beoordeelt het en koppelt het besluit terug. Een beheerder kan het account deactiveren; kinddossiers en gegevens van anderen worden niet automatisch gewist. Een lopend verzoek kun je intrekken.

## Technische grenzen en beheer

ZIP-export gebruikt dezelfde actuele ontvangersrechten als losse bestanden, ook bij schooljaararchieven. Er zijn maximaal 100 bestanden en 100 MB per selectie; de werkelijke gelezen grootte wordt gecontroleerd. De server bouwt de bundel in het geheugen. Een ontbrekend bestand of ingetrokken toegang breekt de download af; er wordt geen gedeeltelijke bundel teruggegeven. Alleen berichtbijlagen, geen kinddossiers of gezondheidsregistraties. ZIP-namen zijn opgeschoond en krijgen een uniek bestandnummer. Geen openbare exportlink, geen serverbestandpad als invoer, `no-store` op de download.

Persoonlijke herinneringen lopen in dezelfde `send_push --loop`-worker als berichtpush. De frequentie staat standaard op 0. De worker claimt het volgende tijdstip atomair zodat twee workers niet beide dezelfde ronde uitvoeren. Hij controleert huidige toegang, actief account/school, ongelezen status, demping, archief, categorie/groep en stiltemodus. Er staat geen berichtinhoud in de push. Bij een tijdelijke verzendfout volgt pas bij de volgende gekozen ronde een nieuwe poging; dit is geen gegarandeerde alarmdienst. Handmatige schoolherinneringen en ontvangstbevestigingen staan hiervan los.

Accountfoto's blijven privé en zijn uitsluitend voor de eigen aangemelde gebruiker opvraagbaar. JPEG/PNG, maximaal 3 MB en 16 miljoen pixels; herschreven naar JPEG met maximaal 512 pixels, zonder oorspronkelijke metadata. De pincode wordt uitsluitend gehasht opgeslagen. Ontgrendeling is aan de sessie, huidige pincode en wachtwoordhash gebonden; pogingen worden op gebruiker/IP beperkt. Een pincodewijziging maakt eerdere ontgrendelingen ongeldig. Appvergrendeling blokkeert ook directe privédownloads en de technische beheeromgeving.

Feedback en accountverzoeken staan onder Hulp → Feedback en accountverzoeken behandelen voor de schoolbeheerder. Behandeling is schoolgebonden. Accountdeactivatie verwijdert pushabonnementen en verhindert nieuwe geauthenticeerde verzoeken, ook met bestaande sessies. De beheerder legt een bewaarbeoordeling vast en voert eventuele afzonderlijke verwijderacties uit volgens het eigen beleid. Het systeem voert geen automatische juridische beoordeling of volledige gegevenswissing uit. Zelfafhandeling en sluiting van de laatste actieve schoolbeheerder worden geblokkeerd.

## Optionele Google- of Microsoft-aanmelding

Standaard uit. Ouders hoeven dit niet te configureren. Een ICT-beheerder registreert eerst een **webapplicatie** bij de provider en configureert privé in `.env`:

```dotenv
OIDC_PUBLIC_ORIGIN=https://ouders.school.example
OIDC_GOOGLE_CLIENT_ID=
OIDC_GOOGLE_CLIENT_SECRET=
OIDC_MICROSOFT_CLIENT_ID=
OIDC_MICROSOFT_CLIENT_SECRET=
OIDC_MICROSOFT_TENANT=
```

Vul alleen de gewenste provider in. Microsoft vereist de exacte tenant-GUID van de school; `common` en automatische toegang voor andere tenants worden niet ondersteund. `OIDC_PUBLIC_ORIGIN` is de publieke HTTPS-origin zonder pad. Registreer exact de callback:

- Google: `https://ouders.school.example/accounts/login/extern/google/callback/`
- Microsoft: `https://ouders.school.example/accounts/login/extern/microsoft/callback/`

Start de web- en eventuele pushcontainer opnieuw met `docker compose --profile push up -d` (zonder pushprofiel als push niet gebruikt wordt). Schoolbeheerder → Hulp → Externe aanmelding koppelen: koppel een bestaand SchoolBrug-account aan het **applicatiespecifieke OIDC subject (`sub`)** dat de eigen identiteitsbeheerder heeft gecontroleerd. Dit is niet een e-mailadres, weergavenaam of automatisch het Microsoft-objectnummer. Laat het subject gecontroleerd uit het ID-token van deze geregistreerde applicatie vaststellen door de identiteitsbeheerder; plak geen tokens in feedback of openbare issues. Koppelingen kunnen worden ingetrokken. Een ingetrokken subject kan niet opnieuw worden toegevoegd via het formulier: de technische beheerder beoordeelt bewust herstel in de database.

Er worden geen accounts aangemaakt, geen ouder-kindkoppelingen afgeleid en geen rechten overgenomen. SchoolBrug-wachtwoordaanmelding blijft beschikbaar. De verplichte extra school-e-mailcode blijft ook na externe aanmelding van toepassing. OIDC gebruikt codeflow met PKCE S256, eenmalige state/nonce, maximaal 10 minuten geldigheid en RS256-handtekening-/issuer-/audience-/tijdcontrole. Alleen vaste providerendpoints worden benaderd. Geen toegang tot mail, agenda of providercontacten; scope is uitsluitend `openid`.

De protocolcontroles zijn met ondertekende fictieve tokens getest. Een echte provideracceptatietest vereist de eigen schoolregistratie en is nog uit te voeren vóór ingebruikname. Controleer ook privacyafspraken met de gekozen provider. Zie de officiële [Google OIDC-handleiding](https://developers.google.com/identity/openid-connect/openid-connect) en [Microsoft OIDC-handleiding](https://learn.microsoft.com/en-us/entra/identity-platform/v2-protocols-oidc).
