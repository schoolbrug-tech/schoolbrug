---
layout: default
home: ../index.html
title: Quick start — English
lang: en
---
# SchoolBrug: simplified first installation

[Documentation](../index.md) · [Full guide](installation.md) · [Nederlands](../nl/snelstart.md)

For a school starting a small pilot with help from an IT administrator. The commands below target a Linux server with Docker. Parents do not install anything on the server. Windows/PowerShell differences are covered in the [full guide](installation.md#windows-11--powershell).

## 1. Prepare the basics

Ask the IT administrator for:

- An updated school server or PC that stays on and does not sleep.
- Docker Engine with Compose, Python 3 on the management computer, and a directory containing the SchoolBrug source code.
- An address such as `parents.school.example`, with DNS and public HTTPS reachability on ports 80/443.
- A mail account or SMTP relay for password recovery, and a protected backup location outside the server.

The example address is a placeholder. Use the school's own hostname. Ordinary website hosting does not automatically support Docker and Python. Coordinate any use of existing website ports with the administrator.

## 2. Choose the address

Use, for example, `https://schoolbrug.yourschool.org`. The ordinary website can stay at `https://www.yourschool.org`. Add a ‘SchoolBrug’ link there.

The current version does not run directly at `https://www.yourschool.org/schoolbrug/`. That address can redirect to the subdomain. Parents at home must be able to reach the server; access on school Wi-Fi alone is insufficient.

## 3. Configure the settings

Open a terminal in the source directory containing `docker-compose.yml`:

```bash
cp .env.example .env
chmod 600 .env
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

Run the last command **twice**. Put the first result in `DJANGO_SECRET_KEY` and the second in `DB_PASSWORD` in `.env`. Keep both secret.

Set `SCHOOLBRUG_HOST`, for example `schoolbrug.yourschool.org`, **without** `https://`, a slash or a port number. Fill in `EMAIL_*` and `DEFAULT_FROM_EMAIL` with the school's SMTP details; the default uses port 587 with STARTTLS. Never upload `.env` to GitHub.

## 4. Start SchoolBrug

```bash
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

Wait for the web and database containers to become healthy. The first build can take several minutes. Database setup runs automatically. A normal installation creates **no demo accounts**.

## 5. Create the administrator

Ask the IT administrator to run on the server:

```bash
docker compose exec web python manage.py begin_setup
```

Open your school's HTTPS address followed by `/accounts/setup/`. Enter the one-time key, school name, administrator name, email address and a strong password. The key expires after 24 hours and is consumed when used.

## 6. Set up the school

Sign in with your email and password. Follow **School inrichten**: school details → school year and groups → teachers and capabilities → import pupils/parents → activation emails → extra email code.

Each teacher or parent receives a private activation link and chooses a password. Verify guardian-child links before inviting anyone. Configure SMTP first. Enter a received verification code before making extra login codes mandatory. Existing administrators can open the same dashboard through Settings → School inrichten en beheren.

## 7. Test with fictional accounts

Check sign-in, a message with a photo, an activity, a parent-teacher appointment and an absence report. Verify that a parent cannot see other classes or children. Test password recovery with real email delivery.

Parents open `https://schoolbrug.yourschool.org/installeren/`. Android may show an installation button; the parent must confirm. On iPhone, use Safari → Share → Add to Home Screen → Add. With normally trusted HTTPS, parents do not install a certificate.

Push notifications require keys and the push worker: follow [Configure push notifications](installation.md#configure-push-notifications). Test delivery on real phones.

## 8. Create and check a backup

From the source directory, on a management computer with Python 3 and Docker access:

```bash
python3 deploy/backup.py /protected/external/backups
```

Replace the path with an existing protected backup location. SchoolBrug is briefly unavailable during backup. Keep `.env` and the matching source version safe and separate. Practise recovery before inviting real parents.

**Ready for a limited pilot does not mean ready for a broad rollout.** Review the remaining security, privacy and administration work with the school. See the [full guide](installation.md).

## Installatiehulp / Installer

[Guided Git installation](git-installation.md): after installing Git, Python and Docker, run `python3 install.py --install-tools` (`py install.py --install-tools` on Windows).

For updates in the same Git directory, run `python3 install.py`. It selects the latest published numbered release (including pilots), skips healthy current deployments and backs up before changes. Use `--local` for a ZIP. See the Git guide for details.
