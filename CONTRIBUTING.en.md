# Contributing to SchoolBrug

[Nederlands](CONTRIBUTING.md) · **English**

## Welcome: coding is not required

We actively welcome school IT administrators, parents, teachers and developers to test and improve SchoolBrug.

| Your experience | Useful contribution |
| --- | --- |
| Parent or teacher | Try a task, identify unclear wording, check mobile navigation |
| IT administrator | Test setup, HTTPS, upgrades, email, notifications and recovery |
| Developer | Fix a bug, improve accessibility or build a small feature |
| Writer or translator | Improve plain-language and technical guides in Dutch and English |

## Share a finding or idea

Use [Test finding](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=test_report.md), [Bug report](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=bug_report.md), or [Improvement idea](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=feature_request.md). Explain what you tried, expected and observed. State the browser and operating system, without personal usernames, machine names or real school addresses. Issue templates accept English or Dutch.

Use fictional data only. Anonymise screenshots and logs before sharing. Never publish pupil data, private messages, passwords, tokens, activation links or production backups. Report security problems through [Private Vulnerability Reporting](https://github.com/schoolbrug-tech/schoolbrug/security/advisories/new).

## Code and technical checks

Use a separate branch and small, reviewable pull requests. Describe the problem, resulting behaviour and validation. Include migrations and an upgrade path for model changes. Schema updates must not silently change bookings, consent choices or guardian relationships.

Install `requirements-lock.txt`, set `DJANGO_DEBUG=1`, and run `python manage.py test` and `python manage.py makemigrations --check --dry-run`. Test concurrency with PostgreSQL. GitHub Actions checks SQLite and PostgreSQL; see [current runs](https://github.com/schoolbrug-tech/schoolbrug/actions).

Test access with at least two schools, two groups and multiple guardians. Changes use POST with CSRF. Uploads remain private and must not be exposed as public proxy files. The service worker must not cache pupil data offline.

Check changed screens on a narrow phone and desktop. Keep the existing navigation recognisable and use clear labels. Do not introduce mandatory paid services into the communication platform. Update both simple and technical documentation when behaviour changes.

Never commit `.env`, databases, uploads, real pupil details, production backups, activation links or push subscriptions. Dependency updates belong in both `requirements.txt` and `requirements-lock.txt`. Document operational changes alongside code changes.

A future mobile client must use the same authorisation rules and allow the school server to be configured. Native store publication and physical device acceptance remain separate work.
