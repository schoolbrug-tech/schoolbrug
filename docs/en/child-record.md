---
layout: default
home: ../index.html
title: Child records — English
lang: en
---
# Per-child results, documents and photos

[Documentation](../index.md) · [Nederlands](../nl/kinddossier.md)

Parents open **Mijn kinderen → child name → Resultaten en kinddossier**, or **Kinddossier** on the pupil profile. Results, Documents and Photos belong to that child only. Parents can read/download, not upload or edit. The school verifies guardian-child links.

A result records subject, test/assignment, date, result and a parent-visible explanation. Results can be numeric or descriptive, such as `8.5`, `satisfactory` or `17/20`. No automatic average is calculated across different tests or grading scales.

## Administrator permissions

In **School inrichten en beheren → Medewerkers**, assign the teacher's groups and enable **Leerlingprofielen en contactinformatie bekijken**, plus the appropriate new capabilities:

- **Kinddossiers en resultaten bekijken** — view child records;
- **Resultaten in kinddossiers toevoegen en wijzigen** — add/edit results;
- **Documenten en foto's in kinddossiers toevoegen** — upload documents/photos.

The new capabilities are off by default for teachers, including existing accounts. Teachers remain restricted to assigned groups. School administrators can manage their own school's records. The Leiding role does not receive access to these new records unless it has technical superuser privileges. Guardian access depends on the verified child link.

## Individual and class entry

Open a pupil profile and **Kinddossier → Resultaat toevoegen**. All entered explanations are visible to linked guardians. Results can be corrected; the current editor and update timestamp are recorded. Complete historical versions of old result values are not stored yet.

For a class, choose **Resultaten voor deze klas invoeren**. Enter the common subject, test title and date, then each pupil's result. Blank results are skipped. Review the preview before confirming. Each row becomes a separate result in the relevant child's record. Parents never receive a class-wide results table.

## Uploads and withdrawal

**Document of foto toevoegen** accepts PDF/JPEG/PNG up to 10 MB per file. Supply a title/date and optionally link to a result belonging to the same child. Photos are resized and re-encoded as JPEG without image metadata. Share only content intended for the linked guardians.

Uploads have no public media URL. Every download and photo preview rechecks school, group, capabilities and guardian links. Pages/files are not stored in an offline cache. Revoking a link prevents subsequent requests; previously downloaded copies cannot be recalled remotely.

**Intrekken voor ouders** hides an item after confirmation. Withdrawing a result also hides its linked files from parents. Authorised staff retain access and can restore visibility. Withdrawal does not delete stored files or backups; retention remains a separate responsibility.

This is a simple communication-oriented child record, not a complete learning-management or pupil-tracking system. There is no automatic report generation, test-norm management or external administration synchronisation.
