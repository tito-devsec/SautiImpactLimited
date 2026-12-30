# Private menstrual support

## Files
- `backend/migrations/versions/015_menstrual_support.py` adds the private request state and unique open request/stock movement constraints.
- `backend/app/modules/menstrual.py` implements age- and school-scoped submission, staff approval, fulfillment, cancellation, balance and monthly aggregate report.
- `backend/app/modules/school_access.py` cancels open requests when consent is withdrawn.
- `frontend/src/events.tsx` adds the Pad support screen to the authenticated client, with age-appropriate actions, bilingual labels, private request history, teacher stock view and reports.
- `backend/tests/test_menstrual_support.py` exercises cross-role/school denial, 6–9 teacher-only workflow, stock failure and exactly-once fulfillment.

## API endpoints
All below use /api/v1 and live PostgreSQL data.

| Method and path | Permission |
|---|---|
| GET /menstrual/my | Student 10–19, own requests only |
| POST /menstrual/my | Student 10–19, active school consent |
| POST /menstrual/my/{request_id}/cancel | Owner; open requests only |
| GET /schools/{school_id}/menstrual/requests | Verified female focal at same school only |
| POST /schools/{school_id}/menstrual/requests | Verified female focal; 6–9 profile, parent consent |
| PUT /schools/{school_id}/menstrual/requests/{request_id} | Verified female focal; approved/fulfilled/declined/cancelled |
| GET /schools/{school_id}/menstrual/stock | Verified female focal; existing inventory ledger balance |
| GET /schools/{school_id}/menstrual/monthly?month=YYYY-MM-01 | Verified female focal; totals only |

The approval sequence is pending → approved → fulfilled, or declined/cancelled. Fulfillment takes the existing organization stock lock and inserts an issue into the existing ledger in the same transaction. Insufficient stock or a closed inventory day prevents changing the request to fulfilled. Repeated fulfillment is idempotent. The existing matron inventory movement endpoints remain the authority for opening stock, loss, adjustment and receipt. No new menstrual tracking, cycle dates, medical advice, or individual information in aggregate export. Adult admin, NGO, guardian, non-focal staff and other students cannot see an individual request.

## Manual testing
1. Apply migration 015. Use synthetic verified school, focal teacher/matron, a 10–12 or 13–19 learner account, and a 6–9 learner profile with verified guardian consent. Record an opening balance of 10 pads using the existing matron inventory API (unique Idempotency-Key).
2. Sign in at /events/ as the student; choose Pad support and request 5 pads. The status is Waiting for teacher. Another student cannot see this request and a second concurrent open request is rejected.
3. Sign in as verified focal, open Pad support. Approve, then Mark provided. School balance falls from 10 to 5. Repeating the fulfilled API action must not reduce stock twice.
4. Confirm the learner sees Provided; try a teacher-created 6–9 request for more than balance and verify it remains approved, not fulfilled.
5. Select a month and verify requested/fulfilled unit counts, without names or identifiers in report output. Withdraw consent and verify open requests cancel and the learner is signed out.

Development evidence: 43 tests passed on clean PostgreSQL after complete upgrade/downgrade/upgrade; the TypeScript/React build succeeded; real Chromium mobile-width test passed the request, approval, fulfillment, balance and learner status workflow in addition to Events. No live child data.
