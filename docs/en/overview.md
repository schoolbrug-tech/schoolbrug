---
layout: default
home: ../index.html
title: SchoolBrug in plain language
lang: en
---
# SchoolBrug in plain language

[Home](../index.md) · [Technical explanation](architecture.md) · [Nederlands](../nl/uitleg.md)

## What is it?

SchoolBrug is a shared place for schools and parents to communicate. Think of a school folder, calendar and message box together. The school runs it on a computer or server it manages. Parents use a phone, tablet or laptop.

## An example

A teacher writes: ‘We are visiting the library on Friday. Please bring a bag.’ Parents in that class can read the message. They also see the activity in the calendar if the school has added it there. A parent with a personal question about their child can message the assigned teacher.

## Who does what?

| Who? | What do you do? |
| --- | --- |
| Parent or guardian | Read news, send messages, report an absence and choose an appointment |
| Teacher | Inform their classes, contact guardians and plan activities or meeting slots |
| School administrator | Configure accounts, children, classes and permissions |
| IT administrator | Maintain the server, connectivity, updates and backups |

Parents receive access through the school. The school checks their relationship to each child. You cannot simply claim a child through your own account. Users have different permissions.

## Do parents need technical skills?

No. The school provides an invitation or personal activation link. You set your own password, open the school's link and sign in. The application interface is currently Dutch.

For a home-screen icon, open the school's installation help at `/installeren/`. It shows instructions for the device. Android may offer an installation button. On iPhone, use Safari → Share → Add to Home Screen → Add. The phone always requires confirmation.

Then enable notifications in SchoolBrug under Instellingen. Notifications work only if the school has configured them and the device gives permission.

## Does a school computer need to stay on?

Yes. That computer runs SchoolBrug. If it is off or unreachable, parents cannot normally open the service. Access on school Wi-Fi alone is insufficient: parents also need access from home. IT arranges a secure internet address, maintenance and backups.

## Is it free?

There are no SchoolBrug software licence fees and the source code is public. Electricity, internet, storage, backups and administration can still cost money or time. Open source does not remove the school's administration responsibilities.

## Can a school immediately enter all its real data?

Start with a small test using fictional data. SchoolBrug is still a pilot. Further work includes consent records, school-year rollover and administrator security. The school and IT team must assess when a real pilot is appropriate.

## Would you like to help?

**School IT staff, teachers and parents are welcome to test and improve SchoolBrug, including people who do not write code.**

- Try a task and explain where you get stuck.
- Check whether instructions make sense on your phone.
- Report a bug using a fictional example.
- Improve plain-language text, accessibility, code or documentation.

[Report a test finding](https://github.com/schoolbrug-tech/schoolbrug/issues/new?template=test_report.md) or read [how to contribute](https://github.com/schoolbrug-tech/schoolbrug/blob/main/CONTRIBUTING.md). Do not share real pupil data, passwords or private messages. Use the [private reporting route](https://github.com/schoolbrug-tech/schoolbrug/security/advisories/new) for security problems.

For installation, the [quick start](quickstart.md) is for the school together with IT; the [full guide](installation.md) contains the server steps.
