# Uitrol

De actuele instructies staan in `../INSTALLATIEHANDLEIDING.md` en `../BEHEERHANDLEIDING.md`.

De Compose-installatie start PostgreSQL, Gunicorn/WhiteNoise en Caddy; demoaccounts worden niet aangemaakt. Vertalen en webpush zijn optionele profielen. Publiceer alleen de HTTPS-proxy en test eerst een afzonderlijke pilot. De oude werkwijze met automatisch seeden, DEBUG=1 en een rechtstreeks gepubliceerde ontwikkelserver is vervangen.
