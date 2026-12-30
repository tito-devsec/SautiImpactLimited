# Implementation notes

The design baseline is the Sauti engineering guide dated 29 December 2026. The running OpenAPI contract is authoritative for implemented paths. The guide's /v1 examples map to /api/v1. The code uses a Python modular monolith, sync SQLAlchemy sessions with bound SQL, Alembic revisions, PostgreSQL and FastAPI routers. There is one deployment image. Service workers and IndexedDB belong to the browser.

## Fourteen phases

| Phase | Available in this branch | Remaining before wider use |
|---|---|---|
| 01 Foundation | Health and database probes, structured request IDs, schema checks, Compose, CI | Deployment-specific TLS and monitoring |
| 02 Authentication | Argon2, encrypted TOTP secret, replay prevention, 30-minute opaque sessions, refresh, revocation and throttled username attempts | Invitations, email verification, recovery, key rotation and edge abuse controls |
| 03 Organizations | Adult provisioning, school modes, verification, NGO memberships and staff suspension | Institutional evidence and formal enrollment review |
| 04 Inventory | Opening balance, issues, losses, daily closure, confirmed receipts and ordered history | Audited reversal and correction workflow |
| 05 Forecasting | Weighted estimate, history checks and a separate Ridge evaluation function | Field validation, school calendar model and alert delivery |
| 06 Assistance | District partner directory, direct invitations, head approval, serialized pledges, partial receipts, workshop completion | Additional visit clearance, rescheduling, cancellation and reminders |
| 07 Voice | Single-use passes, fixed categories, weekly grouping and private receipt lookup | Independent human escalation, staff training and retention schedule |
| 08 Rights | Two-person publication, source field and section, age filtering and keyword lookup | Local legal review, vetted Kiswahili corpus, optional model evaluation |
| 09 Learning | Assessment totals, skipped answers, review threshold and topic requests | Accessible approved lessons and field testing |
| 10 SMS | Simulation using opaque endpoint IDs, independent confirmation, STOP and ACHA | Verified guardian consent, provider and two-way delivery |
| 11 Offline | Server-side deduplication, stale records, scope changes and per-command status | Browser PWA, signed pack manifest and device usability tests |
| 12 Analytics | Private summaries, public approved card count, no student outcomes | Reviewed aggregate publication job and disclosure controls |
| 13 Security | Session revocation, minimum grants for sensitive ledger writes, selected RLS policies and audit events | Independent assessment, retention automation and GitHub admin settings |
| 14 Operations | Dockerfile, Compose, CI and runbook | Managed infrastructure, backups, restore exercise, load test and production sign-off |

## Decisions to preserve

- Use one pad as the inventory unit. Express unmet need as a count of new requests in units. Reconcile delayed fulfilment before recording new demand. A positive incoming pledge never increases physical stock.
- The baseline weights the latest 28 service days from oldest weight 1 to newest weight n. Fewer than seven complete open days, missing dates, stale history or zero observed demand require manual review. Days 7–27 are provisional. The current projection uses a calendar-day window for scheduled arrivals, so check weekend closures and whether supplies will arrive before depletion manually. Evaluate model error with chronological holdouts. The optional Ridge test uses invented data.
- Transactions set school scope from membership. The database enforces row policies on movement, day_close, assessment and command. Cross-institution workflows additionally rely on explicit SQL predicates and invitation checks. Use a non-owner login in the API. Never deploy using the migration role.
- Keep private suggestions separate from incident reporting. No identity or registration is required for public lessons. A receipt is a bearer capability. Metadata such as network logs or a small cohort may identify a learner. Do not promise complete anonymity.
- The optional retrieval adapter accepts an externally reviewed local model snapshot. It is outside the public API. Rights search returns approved references using literal matching. A qualified reviewer must verify source, jurisdiction and section before any publication.
- Record service dates in Africa/Dar_es_Salaam. Measure accuracy, response time and unmet days internally. Do not expose institution names, learner activity, disability, menstruation or contact information publicly.

## Engineering references

| Source | Use in Sauti |
|---|---|
| [FastAPI application structure](https://fastapi.tiangolo.com/tutorial/bigger-applications/) and [OpenAPI 3.1](https://spec.openapis.org/oas/v3.1.0) | Module routers, generated request and response models |
| [PostgreSQL row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html) and [locking](https://www.postgresql.org/docs/current/explicit-locking.html) | Scoped access and concurrent reservations |
| [Alembic](https://alembic.sqlalchemy.org/en/latest/tutorial.html) | Revision order and rollback tests |
| [OWASP ASVS](https://owasp.org/www-project-application-security-verification-standard/) and [API Security](https://owasp.org/API-Security/) | Authorization and abuse test planning |
| [WCAG 2.2](https://www.w3.org/TR/WCAG22/) and [MDN Background Sync](https://developer.mozilla.org/en-US/docs/Web/API/Background_Synchronization_API) | Accessible navigation, browser fallback and manual synchronization |
| [Scikit-learn evaluation](https://scikit-learn.org/stable/common_pitfalls.html) and [multilingual E5](https://huggingface.co/intfloat/multilingual-e5-small) | Leakage prevention and optional semantic retrieval |
| [UNICEF safeguarding](https://www.unicef.org/youthledaction/safeguarding-youth-led-action-initiative) and [DPG Standard](https://www.digitalpublicgoods.net/standard) | Participation safeguards and open development review |
| [Tanzania Personal Data Protection Act](https://pdpc.go.tz/documents/3/PERSONAL_DATA_PROTECTION_ACT_2022.pdf) and [Law of the Child Act](https://oagmis.oag.go.tz/portal/acts/revised/555/download) | Review with qualified local counsel before piloting or publishing rights cards |

These references guide development. No certification, endorsement, legal compliance determination or recognition as a Digital Public Good is claimed.
