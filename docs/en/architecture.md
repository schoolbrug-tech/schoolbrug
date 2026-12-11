---
layout: default
home: ../index.html
title: Technical explanation
lang: en
---
# SchoolBrug — technical explanation

[Home](../index.md) · [Plain language](overview.md) · [Installation](installation.md) · [Nederlands](../nl/techniek.md)

## Architecture

```text
Browser / installed PWA
            | HTTPS
          Caddy
            | internal container network
     Django + Gunicorn -------- PostgreSQL
            |
       private media volume

Push worker ---> browser push service ---> device
```

Python/Django provides server-rendered HTML, forms, sessions and administration screens. CSS and limited JavaScript provide mobile interaction, installation guidance and push registration. WhiteNoise serves static files. There is no separate native mobile client.

Standard Compose exposes only Caddy on ports 80/443. The database and web container are not directly public. Caddy manages HTTPS; Gunicorn handles application requests. The database and uploads use persistent volumes.

## Functional modules

| Module | Responsibility |
| --- | --- |
| `accounts` | School, users, groups, roles, access, school information and audit |
| `students` | Pupils, guardian relationships, imports and privacy preferences |
| `communication` | Conversations, messages, attachments, push, acknowledgements and forms |
| `agenda` | Calendar items, month/list views, read state and iCal/ICS |
| `conversations` | Parent-teacher availability and appointment bookings |
| `activities` | Activities, sign-ups and volunteer requests |
| `absences` | Absence, ongoing illness and recovery reports |
| `portal` | Private documents and basic acknowledgement records |

## Access and data

The server checks access by school, group, child and staff capability. Hiding a button is not authorisation. Parents use school-verified child relationships; teachers receive group assignments. Global Django administration requires instance administrator rights.

Changes use POST with CSRF. Production uses HTTPS and secure session cookies. Login throttling and basic audit logging are present. Authorised download views serve files; the media volume is not a public directory. Photos and logos are checked for format/size and processed to remove metadata. This does not replace independent security review.

PostgreSQL transactions and constraints protect bookings and capacity. SQLite is for local demonstrations and does not run PostgreSQL-specific concurrency tests.

## From sending to reading a message

1. The server verifies that the sender may reach the target audience.
2. The message, recipients and any attachments are saved.
3. Notification work is queued for the push worker.
4. The worker checks access, read state, muting and quiet hours before delivery.
5. A parent opens the conversation; the server updates that user's read state.

An explicit acknowledgement is a separate action. Push uses the browser provider and does not prove a message was read. Notifications contain generic text; the content is retrieved inside SchoolBrug after authentication.

## PWA and hosting

The manifest, icons and service worker support installation and notifications on suitable browsers/devices. The service worker does not keep pupil data in an offline cache. The current standard expects a dedicated hostname at the domain root, such as `parents.school.example`; direct subpath deployment is not supported yet.

## Development and testing

Use Python 3.12, `requirements-lock.txt`, a separate branch and fictional data. Run tests and migration checks as described in [CONTRIBUTING](https://github.com/schoolbrug-tech/schoolbrug/blob/main/CONTRIBUTING.md). GitHub Actions checks SQLite and PostgreSQL. Also check real mobile devices, SMTP, HTTPS and recovery; tests alone do not establish readiness for school deployment.

Include migrations and an upgrade path for model changes. Test permissions with multiple schools, groups and guardians. Keep secrets outside Git. Document dependency and administration changes in the same pull request.

## Useful contributions

IT administrators can test installation, recovery and reachability. Parents can assess mobile usability and clear language. Developers can improve access control, accessibility, school-year rollover, detailed consent and administrator security. See [test findings](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=test_report.md) and [improvement ideas](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=feature_request.md).
