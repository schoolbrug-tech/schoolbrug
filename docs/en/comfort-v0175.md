---
layout: default
home: ../index.html
title: Convenience and accounts v0.175 — English
lang: en
---
# Convenience, help and your account

## Plain-language guide

- **Mark all read:** in Messages, mark your accessible conversations as read. You must still confirm important messages and answer forms yourself.
- **Thanks:** add or withdraw a thank-you on an announcement. It is not a receipt confirmation. Expand long announcements on the group page.
- **Download together:** group → Media en documenten → filter by type/date/year → Deze selectie als ZIP downloaden. Review the selection and store files responsibly.
- **My photo:** Settings → Mijn accountfoto changes your own account photo. Pupil photo permissions remain restricted to authorized staff.
- **Personal reminders:** off by default. Choose at most hourly or daily in Settings. A generic push reminder is sent only for still-relevant unread conversations. Enable device push first.
- **App lock:** optional under Settings. Enter your SchoolBrug password to set a 5–8 digit PIN and inactivity timeout. This setting applies to all your sessions. Recover a forgotten PIN using your password. This is an extra screen lock, not a second authentication factor or a replacement for device locking. Already displayed text is not automatically hidden; the next server request shows the lock screen.
- **Help and what's new:** contact school or submit feedback stored only on the school server. Do not include pupil names, medical data or passwords.
- **Account closure / deletion:** submit a request through Help. School reviews retention requirements and communicates a decision. An administrator can deactivate the account; shared school records and other people's data are not automatically deleted. You can withdraw a pending request.

## Technical limits and administration

ZIP export reuses current recipient authorization, including school-year archive grants. Limits are 100 files and 100 MB; actual bytes are checked while reading. The bundle is assembled in server memory. Missing files or revoked access abort the entire response. Only conversation attachments are included, never private child records or health registrations. Names are sanitized and prefixed with a unique file ID. There is no public export link or user-supplied server path; responses use `no-store`.

Personal summaries run in the existing `send_push --loop` worker. The default frequency is 0. An atomic next-due claim prevents duplicate rounds across workers. Current access, active user/school, unread state, muted/archive flags, category/group preferences and quiet hours are checked. Push contains no message text. A temporary delivery failure waits until the next selected round; this is not a guaranteed alert service. Manual school reminders and receipt confirmations remain separate.

Account photos are private and available only to their own authenticated user: JPEG/PNG, at most 3 MB and 16 million pixels, rewritten to JPEG at up to 512 pixels without original metadata. PINs are stored as password hashes. Session unlock signatures include the current PIN and password hash; attempts are rate limited by user/IP. Changing the PIN invalidates earlier unlocks. App lock also covers direct private downloads and technical administration.

School administrators handle feedback and requests through Help → Feedback en accountverzoeken behandelen. Decisions are school scoped. Account deactivation removes push subscriptions and prevents further authenticated requests, including existing sessions. Administrators record their retention assessment and separately perform any deletion required by school policy. This is not an automated legal assessment or complete data erasure tool. Self-approval and closing the last active school administrator are blocked.

## Optional Google / Microsoft sign-in

Disabled by default. The school's IT administrator registers a **web application** with the chosen provider and privately configures `.env`:

```dotenv
OIDC_PUBLIC_ORIGIN=https://parents.school.example
OIDC_GOOGLE_CLIENT_ID=
OIDC_GOOGLE_CLIENT_SECRET=
OIDC_MICROSOFT_CLIENT_ID=
OIDC_MICROSOFT_CLIENT_SECRET=
OIDC_MICROSOFT_TENANT=
```

Only configure the desired provider. Microsoft requires the school's exact tenant GUID; `common` and automatic multi-tenant access are unsupported. The public origin must use HTTPS and have no path. Register the exact redirect URI:

- Google: `https://parents.school.example/accounts/login/extern/google/callback/`
- Microsoft: `https://parents.school.example/accounts/login/extern/microsoft/callback/`

Recreate web and optional push containers with `docker compose --profile push up -d` (omit the push profile if unused). Through Help → Externe aanmelding koppelen, the school administrator binds an existing SchoolBrug user to the **application-specific OIDC `sub`** verified by the identity administrator. It is not an email address, display name or automatically the Microsoft object ID. The identity administrator must verify it from this registered application's ID token; never paste tokens into feedback or public issues. Bindings can be revoked. A revoked subject cannot be re-added through the form; a technical administrator must deliberately assess database restoration.

No automatic accounts, child relationships or privileges are created. Password login remains available. Mandatory school email-code verification is still required after external login. The code flow uses PKCE S256, one-use state/nonce with a ten-minute lifetime, RS256 signature verification and issuer/audience/time checks. Only fixed provider endpoints are contacted. Scope is `openid` only: no mailbox, calendar or contact access.

Protocol checks were tested using signed fictional tokens. A real provider acceptance test requires the school's registration and must be completed before enabling this feature. Review the chosen provider's privacy arrangements. Official references: [Google OIDC](https://developers.google.com/identity/openid-connect/openid-connect) and [Microsoft OIDC](https://learn.microsoft.com/en-us/entra/identity-platform/v2-protocols-oidc).
