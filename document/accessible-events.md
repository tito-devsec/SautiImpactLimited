# Accessible Events — implementation and manual verification

## Files and design

- `backend/migrations/versions/014_accessible_events.py` — verified focal, authorized NGO-school relationship, school-consented profile and separate portal account/session, event, encrypted RSVP and recipient notice.
- `backend/app/modules/school_access.py` — admin verifies a female trained focal teacher and authorizes NGO-school pairing; teacher enrolls, resets and withdraws consent. Separate short-lived portal token, no staff access and no public registration. Age band only (no name, DOB, phone, disability diagnosis).
- `backend/app/modules/events.py` — bilingual event details, Tanzania offset-aware start time, categories, accessibility, approved image, independent school review, edit/re-approve, cancellation, capacity locked transaction, self-only RSVP, focal-only roster and attendance, generic bilingual notices.
- `frontend/src/events.tsx`, `events.css`, `index.html` — React client at `/events/` with EN/SW, large text, high contrast, labels, 48px controls, on-demand image, empty/loading/error states. Authentication bearer only in memory, no cache of learner information. Existing offline reader and workshop workflow are unchanged.
- `backend/tests/test_events.py` — synthetic role/tenant boundaries and workflow regression.
- `document/openapi.json`, `endpoints.md`, `frontend/src/api.d.ts` — generated contract.

## Endpoints

Visit the full OpenAPI for field constraints. All paths below use `/api/v1`.

| Method/path | Role |
|---|---|
| PUT /admin/schools/{school}/focal | Admin; existing verified school teacher/matron/safeguarding staff, explicit female and safeguarding training verification |
| PUT /admin/schools/{school}/event-partners | Admin; verified NGO-school authorization |
| GET, POST /schools/{school}/learners | Verified focal teacher of that school |
| PUT /schools/{school}/learners/{learner}/consent | Verified focal, revoke or renew recorded consent |
| POST /schools/{school}/learners/{learner}/reset | Verified focal; new credential and revoke old sessions |
| POST /portal/login, GET /portal/me, POST /portal/logout | School-issued student or guardian account; adult login remains /auth/login |
| GET /events/context | Authenticated role and authorized school choices |
| GET, POST /events | Role-scoped list; creation admin or authorized NGO |
| GET, PUT /events/{event} | Read according to school and role; edit organizer, triggers fresh approval |
| POST /events/{event}/approve, /cancel | Verified focal approves; organizer or focal cancels |
| GET /events/images, /events/{event}/image | Reviewed assets; event image uses event-scoped authenticated download |
| PUT /events/{event}/rsvp | Consented student 10–19 only, idempotent upsert and capacity locking |
| GET /events/my | Own learner RSVP, never other pupils |
| GET /events/{event}/roster, /attendance.csv | Verified female focal; CSV omits support, names and phone |
| PUT /events/{event}/roster/{rsvp}/attendance | Verified focal, after start, approved event |
| GET /events/notifications, PUT /events/notifications/{notice}/read | Own current authorized notices; 6–9 guardians see notification-only |

## Manual test (synthetic fixtures only)

1. Start backend using backend README and apply migration 014. Create admin using documented provision command; use the existing organization and staff invitation APIs to create a verified school, teacher and NGO, assign teacher membership and NGO coordinator. Use a different staff account from the admin.
2. Frontend: `cd frontend && npm ci --ignore-scripts && npm run dev`; visit Vite's `/events/`. Its same-origin proxy targets the backend at port 8000. For deployment, run `npm run build:events` before starting Caddy; the compiled app is served from `frontend/public/events/` (generated, not versioned).
3. Sign in as admin, open School access, use the existing staff and NGO UUIDs to verify focal/authorize the NGO. Create an event or sign in as NGO and create one for the authorized school. Set bilingual titles/descriptions, local date/time, capacity and features. Event status is pending.
4. Sign in as verified focal teacher. A pending event notification appears. Open event, approve, enroll a 10–12 learner with school consent and a 6–9 learner with verified parent consent. The credentials shown once are synthetic; create another student to test capacity.
5. Sign in as the student, no OTP needed for this school-issued account; select event, RSVP with support. Switch EN/SW and large text/high contrast. The My events page shows only your own RSVP.
6. As guardian, notifications are the only available screen. No RSVP, roster or learner list. Guardian accounts enrolled after an event approval will receive notices for later approvals/changes, not historical events.
7. As teacher, open event, verify encrypted support is presented only to the focal teacher. Export attendance CSV (pseudonymous code and age band, no private support). After the event starts, mark attendance. Test another school's teacher and NGO cannot read roster.
8. Edit the event before it starts; student cannot see new detail until reapproval. Cancel and verify notice. Withdraw learner consent and verify the session is rejected.
9. Test on low-width Android and with keyboard/screen reader. Browser data is never used as event truth; all screens query the real API.

## Safeguarding boundaries

School consent is a recorded teacher attestation, not proof of local legal compliance. A school must obtain all applicable permissions and learner assent before use. Teacher provides generated credentials directly, no public signup. The focal teacher can withdraw consent and reset credentials. No real child identities in development. The CSV is a restricted operational attendance list, not a public/admin export; keep it protected. Event support is encrypted using existing rotation tooling, scrubbed on cancellation/withdrawal and after 30 days by maintenance; notices expire after 90 days. Those provisional retention limits require school/legal review before a live pilot. No SMS/WhatsApp dispatch or direct contact collection for event notices; the bilingual service payload is ready for a separately consented channel adapter. Existing NEXT-SMS lesson subscriptions remain unchanged.

### Verified development checks

The 42-test backend suite passed on a fresh PostgreSQL database after migration up/down/up. The React TypeScript production build and npm audit passed. A real Chromium smoke test against the FastAPI service exercised admin creation, teacher approval, student RSVP and My events, guardian-only notices, focal roster and CSV export, language switching, large text and high contrast at a 390-pixel viewport. A long-school-name overflow was fixed and retested. Repeat using `backend/ops/browser_events.py` from backend with `PYTHONPATH=.`, Playwright and Chromium installed, a fresh disposable database ending in `_test`, and an existing frontend build. The browser tool is an optional developer check, not a runtime dependency. Screen-reader usability and physical low-end Android hardware still need field testing.
