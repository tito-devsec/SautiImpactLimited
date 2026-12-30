# Frontend feature audit and implementation sequence

Baseline: develop d569c31; backend v0.3.0. The repository contained the signed offline lesson reader and generated TypeScript contracts, not a deployed role-based frontend. The existing NGO workshop flow is a supply/education coordination track with pledge and attendance aggregates, not a general event management system. Preserve it.

| Work package | Baseline gap | Next checkpoint |
|---|---|---|
| Events/accessibility | No general event model, school approval, learner RSVP, support requests or roster UI | Dedicated event workflow and role foundation |
| Auth/roles | Adult staff role/membership, MFA and school verification already exist; pupil/guardian accounts and welfare scope absent | School-issued accounts, explicit focal verification, no minor self-enrollment |
| Menstrual | Aggregate stock and assessment workflows exist, no private individual pad request | School-focal-only requests, stock connection, age/consent rules |
| Safeguarding | Aggregate feedback, safeguarding staff role, but not private case intake and trained welfare assignment | Separate case access, anonymity, escalation, audit |
| Student voice | Existing school pass and category suggestions; polls and club feedback absent | Moderated structured participation |
| Early years | No consented 6–9 profiles or early-stage workflows | Teacher-led, guardian access limited |
| Upper primary | Existing reviewed educational lessons and assessments; no personalized transition checklist | Age-scoped content and checklist |
| Rights education | Reviewed bilingual lessons/media and offline retrieval exist | Age bands and access policy review |
| School/pilot | Verified school profile/mode exists; no pilot status or disability aggregate | Scoped pilot details |
| Notifications | Existing institutional in-app/SMTP and consented daily SMS; no learner event notices | Safe bilingual per-recipient notices without child contact data |
| Reports | Existing aggregate analytics/export; missing requested new module dimensions | Suppressed small-cell aggregate CSV only |

Work sequence: Audit → Events + required consent/role foundations → Menstrual → Safeguarding → Early Years → remaining packages. Each package must update OpenAPI, frontend API types, test school/role boundaries, document manual verification, and pass CI before merge. Do not use real minors or real SMS in dev or CI. Production approval and reviewed content remain separate.
