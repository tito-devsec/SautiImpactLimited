# Confidential safeguarding case workflow

## Files changed
- Migration 016: school welfare assignment, private case and append-only case history.
- `backend/app/modules/safety.py`: student report, anonymous receipt, consent-scoped teacher disclosure intake, focal/welfare-only review and state transitions.
- `backend/app/modules/events.py`, `school_access.py`: school context includes independently verified welfare role; one person cannot hold both focal and welfare assignments for the same school.
- `backend/app/rotate_keys.py`: encrypted case narrative participates in maintenance key rotation.
- `frontend/src/events.tsx`: EN/SW confidential reporting, anonymous receipt tracking, urgent labels, teacher/welfare review and audit history.
- `backend/tests/test_safety_cases.py`: role boundaries, cross-school and peer denial, receipt and encryption, routing and closure.

## Endpoints
All under /api/v1.

| Method/path | Access |
|---|---|
| PUT /admin/schools/{school_id}/welfare | Admin verifies existing independent welfare officer and training |
| POST /safety/report | Consented student 10–19; category, optional details, urgent, anonymous |
| GET /safety/my | Own identified reports only |
| POST /safety/receipt | Consented student at same school with private receipt; identified reports also require ownership |
| POST /schools/{school_id}/safety/cases | Verified focal, 6–9 profile with parent consent and face-to-face disclosure attestation |
| GET /schools/{school_id}/safety/cases | Current assigned focal/welfare officer only |
| GET /schools/{school_id}/safety/cases/{case_id} | Same school/current case worker; decrypt details |
| GET /schools/{school_id}/safety/cases/{case_id}/audit | Same school/current case worker; status history |
| PUT /schools/{school_id}/safety/cases/{case_id}/status | Same school/current case worker; welfare officer only may resolve |

Anonymous reports store no learner or portal-account identifier, but school, time and voluntarily supplied text remain; do not promise absolute anonymity. The random receipt is hashed at rest and is never part of a URL. Only the user who holds the receipt can check an anonymous case's status within their school; another student cannot enumerate cases. Identified reports are self-only. The admin cannot read case narratives or the case roster; assigned current staff can access details and history, and accesses are logged. A role reassignment transfers school responsibility and immediately removes the previous worker's access. No case text is sent over SMS/WhatsApp/email, used for AI training, or published.

Urgent flag affects ordering, not an automated risk diagnosis. The UI explicitly says the app is not a 24-hour emergency service. If welfare assignment is missing the report is still recorded and available to the focal, with a visible routing warning; do not enable a live pilot until both staff are verified and a real escalation and response process is established. Case records require a documented local safeguarding retention policy; consent withdrawal removes learner login but does not erase protection records automatically. Do not store real disclosures in development.

## Manual test
1. Apply migration 016. Create school, verified focal and separate verified welfare staff in admin School access; enroll synthetic 10–19 learner and 6–9 profile.
2. As learner, select Safeguarding, choose category, urgent, anonymous and optional synthetic text. Submit. Confirm receipt appears once; use it to check status. The My identified reports list remains empty for this anonymous case.
3. As teacher, open Safeguarding; urgent case appears without identity. Review and acknowledge then In review. Teacher cannot resolve. As welfare officer, review and resolve. The student's receipt returns Resolved.
4. As a different student, foreign school, unassigned staff, admin or NGO, attempt to list and open the case: denied. Test an identified report and a teacher-created 6–9 report after disclosure. Guardian cannot submit as a child.
5. Review audit history. Verify only the authorized roles see plaintext and no report details appear in logs, notification payloads or public exports.

Verified: 44 integration tests passed with clean PostgreSQL migrations up/down/up. React production build passed, and real Chromium tested anonymous urgent submission, focal acknowledgement/review and independent welfare resolution along with previous features. A live safeguarding process and professional review are still prerequisites.
