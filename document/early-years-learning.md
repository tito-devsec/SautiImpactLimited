# Early Years and reviewed learning library

## Files
- Migration 017, `backend/app/modules/early_years.py`, `backend/app/modules/learning.py`.
- `backend/app/main.py` bounded guardian audio requests, `scheduler.py` voice retention and `rotate_keys.py` encrypted audio rewrap.
- React `frontend/src/events.tsx` and styling: teacher needs/attendance/device workflows, guardian alerts/private voice upload, teacher inbox, and EN/SW learning library plus administrator draft/independent review.
- Integration tests `backend/tests/test_early_learning.py`, generated OpenAPI and frontend types.

## API
All paths are under /api/v1.

| Method and path | Permission |
|---|---|
| GET, PUT /schools/{school}/early-years/{learner}/needs | Verified same-school focal, 6–9 parent-consented profile |
| GET, PUT /schools/{school}/early-years/{learner}/attendance | Same focal, date/status |
| GET, POST /schools/{school}/early-years/{learner}/devices | Same focal, software-only issue tracking |
| PUT /schools/{school}/early-years/{learner}/devices/{issue}/resolve | Same focal |
| GET /early-years/guardian/alerts | Consented guardian, own linked 6–9 absence notices |
| GET, POST /early-years/guardian/voice | Same guardian, private audio metadata / bounded upload |
| GET /schools/{school}/early-years/voice | Same-school focal inbox |
| GET /schools/{school}/early-years/voice/{message}/audio | Same-school focal, encrypted asset playback |
| GET, POST /admin/learning | Admin draft management |
| PUT /admin/learning/{content}/approval?approved=true | Independent admin reviewer |
| GET /learning | Consented student/guardian, age-filtered published content |
| GET /schools/{school}/learning?age_band=6-9 | Verified focal, age-filtered read-only content |
| GET /learning/{content}/media/{asset} | Same age-scoped portal reader or authorized focal, reviewed media only |

## Manual testing
1. Apply migration 017 and enroll a 6–9 learner with verified guardian consent in Learner access. In Early years, teacher selects learner code, records observed hearing/vision/mobility/learning support needs; these are not medical diagnoses.
2. Record an absence and a broken/missing assistive device. Guardian signs in and sees only their own child's absence alert. Teacher can resolve the device issue.
3. Guardian selects a short audio recording of their own voice (maximum 500 KB, no child recordings or unnecessary identifying detail) and submits. Teacher opens the private voice inbox and loads the audio. Other schools, unverified staff, students and admins cannot access it. No public audio URL. Files are bounded, signature-checked and encrypted; this is not full malware/audio-track scanning. Media is deleted by daily maintenance after 30 days or consent expiry/withdrawal. Review a live content-safety process before pilot use.
4. Admin creates a bilingual 6–9 rights story or 10–12/13–19 lesson, with verified source, legal reference where appropriate, expiry and optional independently reviewed audio/sign-video asset IDs. A different administrator approves it. The guardian sees only 6–9 content, the student sees their own age band. Existing public offline lesson packs remain unchanged.
5. Missing audio and sign-language video display a truthful unavailable state. No unreviewed legal claims, generated sign-language approximations, or sample content are published. A school/qualified local reviewer must supply and approve the actual lesson material.

46 backend tests and frontend builds passed; real Chromium mobile-width workflow passed assessment, attendance alert, guardian private audio upload and focal playback, including explicit screen-reader select labels. The existing role-scoped APIs and no-public-minor-signup remain in effect.
