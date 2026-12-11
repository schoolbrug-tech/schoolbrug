# SchoolBrug

[ Nederlands ](README.md) · **English**

[Source code](https://github.com/schoolbrug-tech/schoolbrug) · [Documentation](https://schoolbrug-tech.github.io/schoolbrug/)

Open source school-parent communication that schools can host themselves, licensed under AGPL-3.0-only. Schools manage their own pupils, classes, guardian relationships, staff and data. The communication platform does not require an external school-administration service or payment provider.

## In plain language

SchoolBrug combines a digital school folder, calendar and message box. The school runs it on a computer or server it manages. Teachers share news; parents read and reply on phones, tablets or laptops. The school provides each parent with an account. Parents do not install server software.

An IT administrator handles setup, updates and backups. There are no SchoolBrug software licence fees; electricity, storage and administration can still cost time or money. The project is still a pilot. The application interface is currently Dutch; this English documentation does not change the app language.

**Choose your explanation:** [Plain language](docs/en/overview.md) · [Technical explanation](docs/en/architecture.md) · [Quick start with IT](docs/en/quickstart.md) · [Full installation](docs/en/installation.md)

## Help us: school IT staff and parents wanted

**Are you a school IT administrator, teacher, parent interested in technology, or developer? Please test SchoolBrug and help improve and develop it. You can contribute without writing code.**

- **Parents and teachers:** try mobile navigation, messages, the calendar and appointments. Explain what is unclear or broken.
- **IT administrators:** test installation, secure reachability, upgrades, backup/recovery and notifications.
- **Developers:** improve code, accessibility, security and documentation through small, reviewable pull requests.
- **Everyone:** improve clear instructions and documentation translations.

[Report a test finding](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=test_report.md) · [Suggest an improvement](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=feature_request.md) · [How to contribute](CONTRIBUTING.en.md)

Start with fictional data. Do not put pupil details, private conversations or secrets in public reports. Report security problems through the [private route](https://github.com/schoolbrug-tech/schoolbrug/security/advisories/new).

## Available features

- School-wide and class announcements, newsletters, personal messages and group conversations.
- Photos, videos and document attachments with authorised downloads.
- Unread indicators, read state, muting, archiving, pausing replies and closing conversations.
- Absence reports, ongoing illness and recovery reports.
- Activities, volunteer requests and appointment booking with capacity checks.
- Calendar list/month views, personal revocable iCal feed and manual ICS import.
- Parent-only class chats per configured school year, staff capability settings and private pupil profiles.
- Excel/CSV pupil and guardian imports with a preview.
- Optional browser push with quiet hours, parent activation and optional additional email login codes.
- Urgent acknowledgements, targeted manual reminders, polls and forms.
- School logo, opening hours, contact details and installation help for mobile devices.

Translation and native mobile apps are not currently available. Payments are outside the communication scope. The software has not been independently security-reviewed or approved for broad production use.

## Installation guides

| Language | Simplified | Full |
| --- | --- | --- |
| Nederlands | [Snelstart](docs/nl/snelstart.md) | [Installatie en beheer](docs/nl/installatie.md) |
| English | [Quick start](docs/en/quickstart.md) | [Installation and administration](docs/en/installation.md) |

Production uses PostgreSQL, Gunicorn, WhiteNoise and Caddy with HTTPS. Use a dedicated subdomain; direct subpath deployment is not supported yet. GitHub Pages hosts public documentation only, not the school application or data.

A normal installation creates no demonstration accounts. Keep secrets in a private `.env`; database and uploads persist in Docker volumes. Begin with a limited pilot and test recovery and access from outside school.

## Local demonstration

The Dutch [README](README.md) contains PowerShell demonstration commands. Use Python 3.12 and the pinned dependencies. `beheerder / Welkom123` and similar demonstration credentials are for fictional local tests only. Never use them for real school accounts.

## Tests

Run `python manage.py test` and `python manage.py makemigrations --check --dry-run` with `DJANGO_DEBUG=1`. GitHub Actions checks SQLite and PostgreSQL. Four concurrency tests require PostgreSQL and are skipped on SQLite. Successful automated checks do not prove physical device acceptance, email delivery or deployment readiness.

## Open source and project status

The project code is AGPL-3.0-only; see [LICENSE](LICENSE). Dependencies retain their own licences. The application's source download excludes local configuration, databases, uploads and Git history.

Further work includes detailed consent records, full school-year rollover, retention, stronger administrator MFA and independent security review. See the [product status](PRODUCTSTATUS.md) and [mobile test plan](TESTPLAN-MOBIEL.md), currently in Dutch. Keep public contributions free of real school data and credentials.
