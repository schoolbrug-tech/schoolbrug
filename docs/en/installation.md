---
layout: default
home: ../index.html
title: Installation and administration — English
lang: en
---
# SchoolBrug: installation and initial administration

[Documentation](../index.md) · [Simplified version](quickstart.md) · [Nederlands](../nl/installatie.md)

For the IT administrator. Checked against the source code on **12 December 2026**. This guide describes the standard `docker-compose.yml`, not the customised local PWA test using ports 8080/8443 and a temporary certificate authority. It does not certify or demonstrate a fresh installation at a real school. The application interface is currently Dutch; Dutch interface labels are retained below.

## Short route in v0.15

With Git and Python 3.10+ available, clone the repository and run `python3 install.py --install-tools` (`py install.py --install-tools` on Windows). Run `python3 install.py` again in the same directory for updates. Current healthy installations are skipped; changes are backed up first. See [Git installation and updates](git-installation.md) for behaviour, options and OS requirements. The manual route below remains available. For an extracted release ZIP, deliberately use `python3 install.py --local`.

## 1. Components

| Component | Purpose | Publicly reachable? |
| --- | --- | --- |
| Caddy (`proxy`) | HTTPS, certificates and forwarding to the application | TCP 80/443 |
| Django/Gunicorn (`web`) | Portal, API and authorised file downloads | Through Caddy only |
| PostgreSQL (`db`) | Accounts, pupils, conversations and settings | No |
| Push worker (`push-worker`) | Optional browser notification delivery | No inbound port |

Database, uploads and Caddy certificates persist in Docker volumes when containers are recreated. The communication platform does not require an external school-administration system. Payments are out of scope. Translation is disabled in the current application; do not start the historical translation container as part of this installation.

## 2. Server and responsibilities

The reference deployment is a maintained 64-bit Linux server with Docker Engine and Compose. Install Docker using the [official instructions](https://docs.docker.com/engine/install/ubuntu/) for the chosen operating system. Install Python 3 on the computer running the backup script.

Check that:

- The server remains on, does not sleep, and has reliable networking and time synchronisation.
- Docker starts after a reboot and containers return. `restart: unless-stopped` does not restart a manually stopped container.
- RAM, CPU and disk space are adequate. No verified minimum or capacity per school size has been established; measure during a limited pilot. Videos can dominate storage requirements.
- A named administrator handles updates, access, backups and incidents.
- Backups are stored outside the server and recovery is practised.

Windows with Docker Desktop can support the existing test setup. Linux containers/virtualisation and automatic startup must be configured correctly. An ordinary school PC is not automatically a reliable 24-hour server. Docker Desktop may have its own licensing conditions; SchoolBrug is AGPL-3.0-only.

## 3. School domain and HTTPS

### Recommended: a subdomain

Example: `https://parents.school.example`, alongside `https://www.school.example` for the ordinary website. Replace every `.example` address in this guide with the school's actual details.

1. Create a DNS A record pointing to the SchoolBrug server's public IPv4 address. Add an AAAA record only if IPv6 is properly configured.
2. Coordinate inbound TCP 80 and 443 to Caddy with the network administrator. These are the only ports published by the standard Compose configuration.
3. Use a fixed internal server address when a router forwards traffic. With CGNAT or blocked inbound ports, ordinary port forwarding will not work; arrange another reachable server or a tailored network solution with IT.
4. Ensure ports 80/443 are free on the machine. An existing web server/reverse proxy requires an adapted proxy/Compose setup. Do not start two servers on the same ports.
5. Test from outside the school, for example using mobile data. LAN reachability alone does not provide access for parents at home.

With correct DNS and reachability, Caddy automatically obtains and renews trusted certificates. Preserve its volumes. See [Caddy automatic HTTPS](https://caddyserver.com/docs/automatic-https).

### A path under the existing website

`https://www.school.example/schoolbrug/` is **not a supported direct deployment location in this version**. The manifest, service worker, push requests and several links use root paths. A proxy that merely strips `/schoolbrug/` is insufficient and can also conflict with an existing website service worker.

The school website can provide a link or temporary 302 redirect from `/schoolbrug/` to `https://parents.school.example/`. The address bar then changes to the subdomain. Ask the website administrator to configure this; DNS alone does not create path redirects.

Do not install self-signed certificates on parents' phones for ordinary use. The certificate profiles from the local PC test are temporary testing material only. GitHub Pages can host documentation, but cannot host the Django application or PostgreSQL.

## 4. Source code and configuration

Download the source from the [SchoolBrug repository](https://github.com/schoolbrug-tech/schoolbrug), or use Git:

```bash
git clone https://github.com/schoolbrug-tech/schoolbrug.git
cd schoolbrug
```

Use a reviewed version and open the directory containing `manage.py`, `Dockerfile` and `docker-compose.yml`. The current publication is a pilot, not a stable numbered release.

These commands use Linux/Bash and run from that project directory:

```bash
docker version
docker compose version
python3 --version
cp .env.example .env
chmod 600 .env
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

Generate two independent values with the last command. Keep them on the server/in protected administration storage. Configure `.env`:

| Variable | Value |
| --- | --- |
| `SCHOOLBRUG_HOST` | For example `parents.school.example`; hostname only, no scheme/path/port |
| `DJANGO_SECRET_KEY` | First random value, at least 50 characters |
| `DB_PASSWORD` | Second random value; independent of the Django secret |
| `EMAIL_HOST` | School SMTP server |
| `EMAIL_PORT` | Default `587`, using STARTTLS |
| `EMAIL_HOST_USER` | SMTP username, if required |
| `EMAIL_HOST_PASSWORD` | SMTP password, if required |
| `DEFAULT_FROM_EMAIL` | Valid sender address accepted by the relay |
| `WEBPUSH_*` | Configure later for browser push |
| `LIBRETRANSLATE_URL` | Leave empty; translation is disabled |

The standard Compose configuration sets production mode, PostgreSQL, allowed hosts and the CSRF origin. Keep debug off. Do not publish internal web port 8000 or database port 5432. Proxy headers are trusted because only Caddy should be able to reach the web container. This does not authorise trusting arbitrary proxies/headers.

Setting only `EMAIL_USE_TLS=0` in `.env` does not change standard Compose: it does not forward that variable. The default uses STARTTLS. If the mail system needs another transport setting, IT must explicitly adapt and test the deployment.

Do not change `DB_PASSWORD` only in `.env` for an existing database: the PostgreSQL password must be changed in coordination. Preserve the existing `DJANGO_SECRET_KEY` and VAPID keys during updates and recovery.

### Windows 11 / PowerShell

Use a supported Windows version with Docker Desktop configured for Linux containers/WSL 2. Follow the [official Windows installation instructions](https://docs.docker.com/desktop/setup/install/windows-install/). Install Python 3 and check `py --version`. Open PowerShell in the source directory.

The `docker compose` commands in this guide remain the same. Replace Linux file and Python commands with:

```powershell
Copy-Item .env.example .env
py -c "import secrets; print(secrets.token_urlsafe(64))"
```

Run the Python command twice. Use Windows file permissions to restrict `.env` to the authorised administrator and necessary backup service; `chmod` is not a Windows instruction. For a backup, using an actual protected location:

```powershell
py deploy/backup.py D:\SchoolBrugBackups
```

Replace the example path. Keep Docker Desktop running and sleep disabled. Explicitly check what happens after a Windows reboot and before a user signs in; Docker Desktop is not automatically an unattended school server. This guide does not automatically change firewall or router rules. Prefer the Linux reference deployment for long-running service.

## 5. Start and check health

```bash
docker compose config --quiet
docker compose up --build -d
docker compose ps
docker compose logs --tail=100 web proxy
```

Startup runs migrations and `collectstatic`. Wait for healthy `db` and `web` containers. The proxy starts afterwards. Do not publicly share logs containing personal data or secrets.

From another network, check:

```bash
curl --fail https://parents.school.example/healthz/
```

Expect `{"status": "ok"}` and no certificate warning. Do not use `curl -k` to hide a problem. Also check the sign-in page in a normal browser.

## 6. Create the school and administrator

The IT administrator first authorises setup on the server:

```bash
docker compose exec web python manage.py begin_setup
```

Open `https://parents.school.example/accounts/setup/`. Enter the displayed one-time setup key, school name, administrator name, email address and a strong password. The key expires after 24 hours, is stored as a hash, and is consumed when the administrator is created. Do not share it with parents or teachers. An empty installation cannot be claimed without server authorisation. An existing school cannot be reclaimed through this wizard.

Sign in using the email address and password. Continue with **School inrichten** (school setup):

1. School details: logo, opening hours and contact information.
2. School year and groups: check the dates and assign groups to the appropriate year. This enables annual parent chats; it does not automate year rollover.
3. Staff: enter email addresses, assign groups and select individual capabilities. Teachers do not receive technical administrator privileges.
4. Import pupils and parents: review the Excel/CSV preview before applying it. The school verifies each guardian's authority and child links.
5. Invite accounts: send each person a private activation email. Recipients choose their own password and then sign in using their registered email. Imported parent accounts are included.
6. Extra email code: send a verification code to the administrator and enter it before enabling email challenges for all school accounts. All active accounts need a checked email address; configure and test SMTP first.

Existing administrators can also use this setup dashboard. Open **School inrichten en beheren** from the administrator portal, Settings (including mobile), or `/accounts/inrichten/`. Use the ordinary portal for daily work. The technical `/admin/` is reserved for trusted instance administrators. One installation serves one school. The first administrator is a technical superuser; create teachers through the Staff screen.

No demo accounts are created. Do not run `seed_demo` or `seed_fase2` on a school installation. The existing interactive `setup_school` command remains an alternative for experienced administrators; use one of the two setup routes.

Google/Microsoft sign-in, SMS login and passkeys are not implemented. A phone number is a contact detail, not proof of authority. Email codes provide an extra check, not phishing-resistant MFA. No external identity provider is required for standalone operation.

## 7. Check email

The default SMTP backend uses `EMAIL_*`. Test delivery to your own test account, including its spam folder. You can send a fictional test email to yourself from the management shell:

```bash
docker compose exec web python manage.py shell
```

Enter the following with your own test address:

```python
from django.core.mail import send_mail
send_mail("SchoolBrug test", "This is a fictional installation test.", None, ["administrator@school.example"])
```

Exit using `exit()`. Then check the normal password recovery flow. A successful SMTP call does not prove inbox delivery.

Enable **Extra e-mailcode bij aanmelden vereist** only after all users, including the administrator, have verified working email addresses. Email codes do not replace phishing-resistant administrator MFA; that remains a release item. SMS login is not implemented.

## Configure push notifications

```bash
docker compose exec web python manage.py generate_push_keys
```

Put the generated `WEBPUSH_PRIVATE_KEY` and `WEBPUSH_PUBLIC_KEY` in `.env`. Keep the private key secret. Set `WEBPUSH_SUBJECT=mailto:administrator@school.example`, replacing the example address.

```bash
docker compose --profile push up --build -d --force-recreate web push-worker
docker compose logs --tail=100 push-worker
```

The private/public keys form a pair; do not replace them at every restart. Parents open `/installeren/`, add SchoolBrug to their home screen, and enable notifications in Instellingen. iPhone home-screen push requires a supported iOS version (16.4 or newer). A website cannot skip system confirmation for installation or notifications.

Test a new message with the app open, in the background and with the screen locked. Enabling notifications does not replay old announcements. Browser push uses Apple/Google/Mozilla infrastructure and requires internet access. The app sends a generic notification, without the pupil's name or full message content on the lock screen. Muting, reading and daily quiet hours affect delivery. Disable notifications before signing out on shared devices.

A navigation badge is separate from push: unread conversations have a pink background, while new/changed calendar items have their own count. Viewing clears the user's state, including on another device after refresh. A required acknowledgement remains a separate action.

## 8. Backup and recovery

From the project directory, with Python 3 and Docker access on the management computer:

```bash
python3 deploy/backup.py /protected/external/backups
```

The script temporarily stops `web`, dumps PostgreSQL and copies private media. It restarts the web container in a `finally` block. Only completed backup directories lose the `.incomplete` suffix. The script does not schedule backups or delete old ones. Arrange frequency, retention, encryption and verification yourself. Keep `.env` and the matching source code separately; both matter for reliable recovery. A copy on the same PC does not protect against losing that PC.

### Practise recovery on a separate machine first

Use a separate, empty recovery installation with the correct source and settings. Leave production intact. Prevent the test from emailing or notifying real parents; do not start a push worker. Configure a separate test hostname before opening the restored app.

**The following `pg_restore --clean` command replaces data in the selected database. Use it only in the verified, empty recovery installation.** Check the working directory, Compose project, volumes and backup paths first.

```bash
docker compose up -d db
docker compose create web
docker compose cp /backup/schoolbrug-BACKUP/database.dump db:/tmp/restore.dump
docker compose exec -T db pg_restore -U schoolbrug -d schoolbrug --clean --if-exists --no-owner --no-acl /tmp/restore.dump
docker compose cp /backup/schoolbrug-BACKUP/media/. web:/app/media
docker compose run --rm --no-deps --user root web chown -R 10001:10001 /app/media
docker compose run --rm --no-deps web python manage.py migrate --noinput
```

Replace the backup paths. Start `web` and `proxy` only after configuring the test hostname, ports and mail capture:

```bash
docker compose up -d web proxy
```

Check sign-in, parent-child relationships, an attachment, the school logo, calendar and a booking. Record the date and recovery test result. Return to actual service only under the school's recovery procedure.

## 9. Updates and routine administration

1. Back up and record the current source version.
2. Try the intended update and migrations in a test installation.
3. Obtain the reviewed source code; preserve `.env` and Docker volumes.
4. Also stop any active push worker during maintenance. Restart with the same push profile if used.
5. Build and start:

```bash
docker compose up --build -d
```

With push:

```bash
docker compose --profile push up --build -d
```

Check health, sign-in, media and notifications. Startup applies migrations automatically. Old duplicate bookings can block a migration; resolve them carefully after backup. Do not simply run old code against an updated database; use the matching backup when reverting.

`docker compose stop` stops containers without deleting volumes. **Do not use `docker compose down -v` on a school installation:** it can delete the database and uploads. Monitor disk space, certificate renewal, mail errors and backups. Maintain the OS, Docker and dependencies.

## 10. Acceptance before inviting parents

- HTTPS works outside school without warnings; reboot and recovery have been tested.
- Parents see only their own children and authorised school/group information; teachers have only their assigned permissions.
- Parent activation, password recovery, messages, files, calendar, appointment booking and absences work using fictional accounts.
- Real iPhone and Android devices have been tested, including PWA, new push delivery and shared-device sign-out.
- The school has arranged administration, privacy policy, retention, access and incident response.
- Open release items such as more detailed consent records, school-year rollover, administrator MFA and independent security review have been assessed. The software has not been declared production-ready.

## 11. Troubleshooting

| Problem | First check |
| --- | --- |
| Ports 80/443 already in use | Existing web server; separate host or an IT-managed proxy setup is needed |
| HTTPS not trusted | DNS A/AAAA, clock, inbound ports and proxy logs; do not ignore the warning |
| Sign-in/CSRF fails | Hostname only in `SCHOOLBRUG_HOST`, correct HTTPS URL, recreate containers after env changes |
| Parent cannot see a class | Active account/pupil, correct guardian link, group and school year |
| Email missing | SMTP details, sender, TLS/relay requirements, spam folder and logs |
| Push missing | VAPID pair, worker, permission, mute/quiet hours, new message and internet |
| Old styling | Refresh or close/reopen the PWA; verify that the new build is running |
| `/schoolbrug/` deployment fails | Use a subdomain; direct subpath deployment is not supported yet |

## Sources

- [Install Docker Engine](https://docs.docker.com/engine/install/ubuntu/)
- [Caddy automatic HTTPS](https://caddyserver.com/docs/automatic-https)
- [PWA installation and platform differences](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable)
- [Apple: add a website as an app](https://support.apple.com/en-gb/guide/iphone/iphea86e5236/27/ios/27)
- [GitHub Pages is static hosting](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)

## v0.10 checks

- Administrator onboarding: `/accounts/inrichten/`; first empty installation: `begin_setup` and `/accounts/setup/`.
- PostgreSQL remains the production database. Test settings explicitly disable proxy trust; production trusts only the isolated proxy appending the actual client IP as the last X-Forwarded-For element.
- New migrations cover one-time setup authorisation and recognisable attachment metadata. Back up first and preserve volumes and `.env`.
- Replaced pupil profile photos are removed from active storage after a successful database commit if no pupil still references them. Historical backups have their own retention policy and are not erased by this change.
- `deploy/back-up.sh` delegates to `deploy/backup.py`. It checks the PostgreSQL archive structure and writes SHA-256 checksums for the dump and media. This does not replace a real restore exercise. Previous backups are never automatically removed.
- Settings → Testmelding sturen sends a generic self-test only to the current registered device. Provider acceptance does not prove receipt: inspect the physical phone, also with the PWA closed.
- Activation and login emails require real SMTP delivery. The local PWA test uses console email and does not prove mailbox delivery. Do not enable mandatory email codes there without configuring working SMTP first.
- Per-purpose consent, full school-year rollover, strong administrator MFA, privacy processes and independent security review remain release criteria.

See also [Child records and results](child-record.md).


## v0.175

[Convenience, accounts and optional external sign-in](comfort-v0175.md)
