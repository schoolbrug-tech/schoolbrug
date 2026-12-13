---
layout: default
home: ../index.html
title: Health information — English
lang: en
---
# Health information and arrangements

Version 0.16 provides a private health section per child. Store only information necessary for school guidance and safety. Establish the lawful basis, applicable health-data exception, access rules, review process and retention policy before using real data. This is not a full care administration system or alarm service.

Parents open the pupil profile and select **Gezondheid en afspraken**. Submit allergy information, relevant health needs, medication arrangements or other necessary information. For medication, record supplied instructions, storage location, agreed times and the parental request separately. No dose is calculated by the software.

New submissions appear immediately as awaiting school review. They do not silently replace existing arrangements. Contact school directly for urgent changes: the portal is not continuously monitored and sends no medical push notifications. A proposed withdrawal also requires school review. Expired end dates and reached check dates are visibly marked for follow-up, not medically interpreted.

Administrators grant separate medical view, submit and review permissions, plus pupil access and the relevant class assignment. These permissions default to off for new teachers; leadership has no automatic medical access. Give substitute staff only the necessary assignments and withdraw them when the task ends. The trusted technical administrator can technically access stored data.

Authorized staff use **Gezondheid: doornemen** for pending changes within their permitted pupils. Compare earlier and proposed values; accept or reject with an explanation. Separately record whether information was received, a school arrangement was confirmed, or no execution arrangement exists. A parental request does not automatically authorize or oblige a teacher to perform a medical action. Follow school protocols; accepting information is not a clinical assessment.

Old proposals cannot overwrite a more recent accepted version. Reject an outdated proposal with a reason and submit a fresh one if needed. Repeated submission of the same form does not create duplicate changes or decisions.

Parents only access active linked children. Staff access remains bounded by current permissions and class assignments. Each request checks links again. Health pages use private/no-store caching and no referrer and are never cached offline. There is no medical export, attachment or download feature in v0.16. General profiles, class lists and ordinary message/push flows do not expose this content.

Views, proposals, review decisions and history access are recorded. The access log contains actor, time and action, without medical content. Only school administrators can inspect that log per child. Change history remains under the same medical access rules.

On upgrade, existing non-empty health fields become pending proposals for review. Original values remain intact and can be inspected through an audited administrator-only page; the generic technical student form no longer exposes them. Review necessity and accuracy before accepting imported data.

Set a retention policy. The following numbers are examples, not legal retention requirements:

```bash
docker compose exec web python manage.py prune_medical_history --school-id 1 --audit-days 180 --history-days 365
```

Default behaviour only counts candidates. Add `--apply` to remove old access logs and redact old finalized revision content. Current records, pending proposals and the latest accepted decision are retained. Optionally add `--clear-reviewed-legacy` to clear original fields after their imported proposals have been processed. Always inspect the dry run first. The command applies only to the selected school; it does not delete current or withdrawn records. Student departure and full deletion require a separate retention decision. Manage backups and previously made copies separately. Schedule cleanup only after school policy is established.

Medication times are recorded arrangements only. Medication administration logs, treatment advice, dose calculation, emergency monitoring and medication reminders are outside this release.
