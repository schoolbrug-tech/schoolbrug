---
layout: default
title: Publiceren op GitHub Pages / Publishing on GitHub Pages
lang: nl
---
# De handleidingen publiceren / Publishing the guides

[Documentatie / documentation](index.md)

## Nederlands

Deze map is voorbereid voor GitHub Pages met Jekyll. Alle vier handleidingen zijn gewone `.md`-bestanden die ook rechtstreeks in een GitHub-repository leesbaar zijn. Een meegeleverde lokale layout verzorgt de opmaak; er zijn geen externe lettertypen, analytics of een betaald thema nodig.

### Publiceren vanuit de repository

1. Plaats de **hele map `docs/`** in de hoofdmap van de SchoolBrug-repository, naast `docker-compose.yml`. Neem ook `_config.yml` en `_layouts/default.html` mee.
2. Gebruik voor GitHub Free een openbare repository. Controleer vóór publicatie dat er alleen broncode en fictieve voorbeelden in staan: geen `.env`, databases, back-ups, certificaatsleutels, uploads, oudergegevens of activatielinks. Ook Git-historie moet geschikt zijn voor publicatie.
3. Vul in `docs/_config.yml` bij `baseurl` voor een projectsite de repositorynaam in met een slash ervoor, bijvoorbeeld `"/REPOSITORY_NAAM"`; vervang de placeholder. Voor een `OWNER.github.io`-repository of een eigen documentatiedomein op de root blijft dit `""`.
4. Open in GitHub **Settings → Pages**.
5. Kies bij **Build and deployment → Source** de optie **Deploy from a branch**.
6. Kies de branch met de documentatie, bijvoorbeeld `main`, en de map **`/docs`**. Kies **Save**.
7. Wacht tot de Pages-build is voltooid. GitHub toont de echte publicatie-URL; die is afhankelijk van de eigenaar en repositorynaam.
8. Open de startpagina en alle vier handleidingen. Controleer ook taalwissel, interne sectielinks en mobiel gebruik.

De links in Markdown zijn relatief. `jekyll-relative-links` zet `.md`-links om naar de gegenereerde HTML-pagina’s. De plugin gebruikt de ingestelde `baseurl`; de layout gebruikt relatieve navigatie; er staat geen verzonnen repositorynaam of vast schooldomein in de siteconfiguratie. Voeg geen `.nojekyll` toe: dat zou de Markdown-build uitschakelen.

Deze route is gekozen omdat ze weinig inrichting vraagt. GitHub ondersteunt ook een eigen Actions-build. Wie zo’n workflow toevoegt, moet dezelfde Jekyll-plugin en de juiste project-URL meenemen; die workflow is hier niet aangemaakt of uitgevoerd.

### Wat hiermee niet wordt gepubliceerd

GitHub Pages is statische hosting. SchoolBrug-aanmeldingen, Python, PostgreSQL, privébestanden en de school-PWA blijven op de schoolserver. Het schooladres `ouders.school.example` wijst naar die server, niet naar de documentatiesite.

De projectrepository is `schoolbrug-tech/schoolbrug`; daarvoor staat `baseurl` op `/schoolbrug`. Pas dit bij een fork aan. Controleer de daadwerkelijk uitgevoerde builds in GitHub Actions en de site-URL in Settings → Pages; een lokale linkcontrole bewijst geen geslaagde publicatie.

### Onderhoud

Wijzig de Nederlandse én Engelse versie wanneer installatiegedrag verandert. Houd de eenvoudige versie kort; zet uitzonderingen in de uitgebreide handleiding. Verhoog bij een toekomstige release de beschreven versie/datum. Controleer voorbeelden op geheimen en behoud de relatieve links.

## English

This directory is prepared for GitHub Pages with Jekyll. All four guides are ordinary `.md` files that can also be read directly in a GitHub repository. The included local layout provides styling without external fonts, analytics or a paid theme.

### Publish from the repository

1. Put the **entire `docs/` directory** in the SchoolBrug repository root, next to `docker-compose.yml`. Include `_config.yml` and `_layouts/default.html`.
2. For GitHub Free, use a public repository. Before publication, verify that it contains only source code and fictional examples: no `.env`, databases, backups, certificate keys, uploads, parent details or activation links. Git history must also be suitable for publication.
3. In `docs/_config.yml`, set `baseurl` to the repository name with a leading slash for a project site, for example `"/REPOSITORY_NAME"`; replace the placeholder. Leave it as `""` for an `OWNER.github.io` repository or a custom documentation domain served at its root.
4. In GitHub, open **Settings → Pages**.
5. Under **Build and deployment → Source**, select **Deploy from a branch**.
6. Select the documentation branch, for example `main`, and **`/docs`**, then **Save**.
7. Wait for the Pages build to finish. GitHub shows the actual publication URL, based on the owner and repository name.
8. Open the landing page and all four guides. Also check language switching, section links and mobile display.

Markdown links are relative. `jekyll-relative-links` converts `.md` links to generated HTML pages. The plugin uses the configured `baseurl`; the layout uses relative navigation; no invented repository name or fixed school domain is embedded in the site configuration. Do not add `.nojekyll`, which would disable the Markdown build.

This route was chosen for its small setup requirement. GitHub also supports custom Actions builds. A custom workflow must preserve the Jekyll plugin and correct project URL; no such workflow was created or run here.

### What this does not publish

GitHub Pages is static hosting. SchoolBrug sign-in, Python, PostgreSQL, private files and the school PWA stay on the school server. The school's `parents.school.example` address points to that server, not the documentation site.

The project repository is `schoolbrug-tech/schoolbrug`, with `baseurl` set to `/schoolbrug`. Adjust this for a fork. Check actual builds in GitHub Actions and the site URL in Settings → Pages; local link checks do not prove successful publication.

### Maintenance

Update both Dutch and English when installation behaviour changes. Keep the simplified guide short and put exceptions in the full guide. For a future release, update the documented version/date. Check examples for secrets and preserve relative links.

## Bronnen / Sources

- [GitHub: create a Pages site](https://docs.github.com/en/pages/getting-started-with-github-pages/creating-a-github-pages-site)
- [GitHub: Markdown/Jekyll pages](https://docs.github.com/en/pages/setting-up-a-github-pages-site-with-jekyll/adding-content-to-your-github-pages-site-using-jekyll)
- [GitHub Pages supported dependencies](https://pages.github.com/versions/)
- [Jekyll relative links](https://github.com/benbalter/jekyll-relative-links)
- [What GitHub Pages hosts](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)
