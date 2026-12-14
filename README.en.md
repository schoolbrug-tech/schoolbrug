# SchoolBrug v0.176

[Nederlands](README.md) · **English**

**Open source communication between school and home, hosted on the school's own server.**

[Documentation](https://schoolbrug-tech.github.io/schoolbrug/) · [Releases](https://github.com/schoolbrug-tech/schoolbrug/releases) · [Report a test finding](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=test_report.md) · [Contribute](CONTRIBUTING.en.md)

SchoolBrug brings school messages, the calendar and information about your child together. Teachers share news and activities. Parents read, respond, report absences and book parent-teacher meetings from a laptop, tablet or phone.

The school manages accounts, groups, guardian-child links and data. There is no mandatory external school administration system, payment provider or central SchoolBrug cloud. The software is **AGPL-3.0-only**, with no SchoolBrug subscription or software licence fees. Hosting, electricity, storage, email and maintenance can still cost time or money.

**Status: v0.176 is a pilot release.** Start with fictional data and a small test group. The application has not been independently security-reviewed or approved for broad production deployment.

## Install and update

With Git and Python 3.10+ available:

```bash
git clone https://github.com/schoolbrug-tech/schoolbrug.git
cd schoolbrug
python3 install.py --install-tools
```

On Windows, use `py install.py --install-tools`. The helper can install missing Git/Docker tools through WinGet, Homebrew or supported Debian/Ubuntu packages. Suitable existing tools are not reinstalled. Package management, administrator access, Docker Desktop/virtualisation and any OS confirmations must be available; Python itself is not installed by the script.

For an existing Git installation, run `python3 install.py` again in the same directory. It selects the latest published numbered SchoolBrug release, **including pilot releases**, backs up before changes, and applies the source update and migrations. An already current, healthy installation is skipped. Local source edits and unsafe downgrades are not overwritten. `.env`, accounts, the database and private files are preserved. The default backup directory is next to the checkout; also keep a copy off the server.

Prerequisites only: `python3 install.py --check`. Deploy a reviewed ZIP or local development checkout: `python3 install.py --local`. Deliberately refresh images within their configured versions: `python3 install.py --refresh-images`. Application dependencies remain pinned; the helper does not update the whole operating system.

DNS, hostname/HTTPS, SMTP, push and off-server backups still need configuration. See [Git installation and updates](docs/en/git-installation.md) and the [full guide](docs/en/installation.md).

## Results and child records

Each child's record has results (grades or descriptions), documents and photos. Teachers can add individual results or review and publish class entries. Parents see only their linked child. The new teacher capabilities are off by default; administrators enable them per staff member within assigned groups. Uploads: PDF/JPEG/PNG up to 10 MB per file. See [child records](docs/en/child-record.md).

## See the interface

Group management for school administrators on a computer:

![SchoolBrug group management with natural ordering, editing and pupil placement](docs/assets/screenshots/desktop.jpg)

The child portal for parents at a mobile screen width:

<img src="docs/assets/screenshots/mobile.jpg" alt="Mobile SchoolBrug interface showing school, group, child and navigation" width="300">

These are screenshots of the working v0.176 web interface using fictional data only. The mobile image uses a 390 × 844 browser viewport. It is not a native app screenshot and does not demonstrate notification delivery to a phone. The application interface is currently Dutch.

## What can it do?

| For schools and teachers | For parents and guardians |
| --- | --- |
| Publish school-wide, group or individual messages | Read school news and contact staff privately |
| Share photos, videos and PDFs | View and download authorised attachments |
| Request urgent acknowledgements and send targeted reminders | Explicitly acknowledge important messages |
| Publish polls/forms with deadlines, results and CSV export | Submit answers and edit them before the deadline |
| Manage events and volunteer requests | Use list/month calendar views and a private iCal feed |
| Offer meeting availability across multiple weeks | Book or cancel an available appointment |
| Review and process absences | Report absence, ongoing illness and recovery |
| Import pupils and guardian links using Excel/CSV | Access only linked children |
| Assign teachers to groups and select individual capabilities | Join optional annual parent-only class chats |
| Configure the school's logo, hours and contact details | Find school information in one place |

Unread messages and new calendar items have counters. Conversations can be archived or muted. Browser push includes quiet hours and a test notification to the current device. File and pupil access is checked against school, group and guardian-child links.

## School setup after installation

The installer displays the one-time key. For a manual installation, the IT administrator runs once after starting the server:

```bash
docker compose exec web python manage.py begin_setup
```

Open `https://<your-school-host>/accounts/setup/` and enter the one-time key. Create the school and first administrator using an **email address and a password of your choice**. An arbitrary visitor cannot claim the installation without the server-issued key. The key expires after 24 hours and is consumed on use.

After signing in, **School inrichten** guides the administrator through:

1. School information, logo and opening hours.
2. School year and groups.
3. Teachers, their groups and capabilities.
4. Pupil/parent imports with a preview before applying changes.
5. Private activation emails: everyone sets their own password.
6. Optional additional email login codes, enabled only after the administrator enters a received verification code.

Existing administrators can use the same dashboard through Settings → **School inrichten en beheren**. A normal installation creates no demonstration accounts. The first administrator is the trusted technical instance administrator; teachers do not receive those privileges.

Other changes include rejecting expired bookings, filtering appointment slots by week, delivering school-wide announcements to staff, giving school administrators access to their own school's forms, and recognisable attachment names. See the [changelog](CHANGELOG.md).

## Installation: simple or technical

| Guide | Nederlands | English |
| --- | --- | --- |
| What SchoolBrug does, in plain language | [Eenvoudige uitleg](docs/nl/uitleg.md) | [Overview](docs/en/overview.md) |
| Getting started with school IT | [Snelstart](docs/nl/snelstart.md) | [Quick start](docs/en/quickstart.md) |
| Server, domain, SMTP, updates and recovery | [Volledige installatie](docs/nl/installatie.md) | [Full installation](docs/en/installation.md) |
| How the software works | [Technische uitleg](docs/nl/techniek.md) | [Architecture](docs/en/architecture.md) |

The standard deployment uses Docker Compose, PostgreSQL, Django/Gunicorn and Caddy with HTTPS. Use a dedicated subdomain such as `parents.school.example`. Direct deployment under `/schoolbrug/` on an existing website is not yet supported; linking or redirecting to the subdomain is possible. GitHub Pages hosts public documentation only.

An IT administrator must arrange external reachability, email delivery, updates and recoverable backups. A sleeping PC or a server reachable only on school Wi-Fi is not enough for parents at home. Configure real SMTP for activation, password recovery and login codes. PostgreSQL is the production database; SQLite is for local demonstrations.

## On a phone

SchoolBrug is a **PWA**: a website that can be added to the home screen. Parents open their school's address followed by `/installeren/` for device-specific instructions. Android may offer an installation button; on iPhone, use Safari → Share → Add to Home Screen. Users still confirm installation themselves.

Native iOS/Android apps are not available. Push requires HTTPS, configured push keys, a running worker and device permission. Check physical receipt using **Settings → Testmelding sturen**, including with the PWA closed. Private messages and pupil information are not stored in an offline cache.

## Help build it: school IT staff and parents wanted

**Are you a school IT administrator, teacher, parent with coding experience, or someone who can spot confusing controls? Help test and improve SchoolBrug. You can contribute without writing code.**

- **Parents and teachers:** try login, messages, the calendar and appointments on real phones and laptops. Explain where you get stuck.
- **IT administrators:** test a clean installation, upgrades, SMTP, push and a real backup/restore exercise.
- **Developers:** submit small, reviewable improvements to features, security, accessibility, tests or documentation.
- **Everyone:** help keep the Dutch and English documentation clear and current.

[Report a test finding](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=test_report.md) · [Suggest an improvement](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=feature_request.md) · [Contribution guide](CONTRIBUTING.en.md)

Use fictional data. Never put real pupil data, private conversations, tokens, activation links or passwords in public reports. Report security issues through the [private route](https://github.com/schoolbrug-tech/schoolbrug/security/advisories/new).

## Development and tests

Local demonstration using PowerShell and Python 3.12:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
$env:DJANGO_DEBUG='1'
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_demo
.\.venv\Scripts\python.exe manage.py seed_fase2
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Demonstration credentials such as `beheerder / Welkom123` are for fictional local tests only. Never use them on a school server or expose this development server publicly.

```powershell
.\.venv\Scripts\python.exe manage.py test --settings=config.test_settings
.\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
```

v0.176 validation covers PostgreSQL and SQLite regression tests, the Git updater on Windows, real HTTP forms, version upgrades and desktop/mobile browser views. Exact results are recorded in the [test status](KWALITEIT-EN-TESTSTATUS.md). Real Google/Microsoft login still needs acceptance testing with the school registration; these checks do not prove physical push receipt, real SMTP delivery or complete accessibility. See the [mobile test plan](TESTPLAN-MOBIEL.md).

## What remains?

Complete per-purpose consent, automatic school-year rollover, comprehensive retention/deletion processes, stronger administrator MFA and independent security review remain open. Explicit read-only archives and account-closure requests are available but do not replace these wider processes. Optional Google/Microsoft login requires school configuration and real acceptance testing. Email codes are not phishing-resistant MFA. SMS login, automatic translation and native apps are not built. Payments are outside the communication scope.

See the [product status](PRODUCTSTATUS.md). Project code is AGPL-3.0-only; dependencies retain their own licences. See [LICENSE](LICENSE), [DEPENDENCIES.md](DEPENDENCIES.md) and [SECURITY.md](SECURITY.md). The in-app source download excludes local configuration, databases, uploads and Git history.


## Health information and arrangements — v0.16

Open **Pupil profile → Gezondheid en afspraken** to submit necessary allergy information, relevant health needs and medication arrangements for a linked child. New submissions are immediately visible as awaiting school review inside the private module. Existing arrangements change only after an authorized staff member processes the proposal. Previous values, source, decisions and the current version remain distinguishable; concurrent edits cannot silently overwrite one another.

Administrators grant separate view, submit and review permissions within assigned classes. Medical permissions default to off for new teachers. Pupil access and an appropriate class assignment are also required. Leadership has no automatic medical permissions. Linked parents can submit and read, but cannot approve on behalf of school.

Medication times are recorded arrangements, not alarms or a medication administration record. A parental request and a confirmed school arrangement are separate. Schools remain responsible for necessity, lawful processing, applicable health-data exceptions, medical protocols, staff arrangements and retention. The software supplies no treatment advice or dose calculations.

See [Health information](docs/en/health.md). The v0.17 portal and v0.175 convenience improvements are included. See [roadmap](ROADMAP.md).


## New in v0.17

- Child portal with emergency contacts, tabs and a scoped child switcher. Emergency contacts receive no account access.
- A separate ordinary contact/profile change overview; health submissions retain their own protected workflow.
- New shared child conversations with explicitly selected guardians and assigned co-teachers, without merging existing private conversations.
- Message search and unread/type/child/group/year filters; a central library of authorized group attachments.
- Notification preferences by category and group, rechecked by the push worker, alongside optional quiet hours.
- Week/day navigation and Today in the calendar; one activity form with multiple groups, whole days, RSVP and volunteer/material requests.
- Light/dark/high-contrast themes, visible keyboard focus and reduced-motion support.
- Versioned announcement corrections and history. Earlier explicit confirmations remain in the correction history and do not silently confirm revised text.
- Explicit school-year sealing, verified historical guardian/child/group mappings and revocable archive access. New entrants receive no old conversations. Archive grants do not unlock health records.

See [using v0.17](docs/en/portal-v017.md). See the convenience features below.


## New in v0.175

- Mark accessible conversations read without confirming receipts or answering forms.
- Optional personal push reminders (off/hour/day), honoring current access, notification preferences and quiet hours.
- Authorized group-library ZIP downloads: up to 100 files and 100 MB; no private child records or health data.
- Announcement thank-yous, expandable long posts, compact conversations with date dividers and explained read status.
- Private own-account photo, show/hide password and optional inactivity PIN; pupil photos retain staff-only editing permissions.
- Optional Google/Microsoft code flow with PKCE and verified binding to existing users; no automatic registration or email-based account linking.
- Help, release highlights, school-only feedback and a reviewed account-closure/deletion request workflow.

See the [plain-language and technical guide](docs/en/comfort-v0175.md). School IT administrators, parents with programming experience and other volunteers are invited to test using fictional data, report bugs, improve documentation and contribute code. Start with [Contributing](CONTRIBUTING.md); never disclose real children's data in public issues.


## Group management — v0.176

Groups use natural numeric/letter ordering with administrator ranking overrides. Through **School inrichten → Groepen beheren**, administrators correct names, staff and parent-chat settings and review pupil-placement corrections. Guardian links and child records are retained. See [group management](docs/en/group-management.md).
