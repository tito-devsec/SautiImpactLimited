# Public website and stakeholder portal

## 1. Baseline and scope

The existing events client uses school permissions. Keep it separate from the public website and from verified external organizations. The original standalone design study did not provide working forms. The production client uses same-origin FastAPI requests. The private static preview intentionally disables network calls, form entry and sign-in.

| Page | Existed in base branch | Matched reference | Mock data in base | Gap addressed |
|---|---|---|---|---|
| Home, About | No | No | None | Hero, mission, ages, pilot scope and team placeholder |
| Program list and four details | No | No | None | Bilingual pages and age boundaries |
| Schools and partners | No | No | None | Adult intake and pilot forms |
| Events list and detail | Internal only | No | Internal API | Publish separate, reviewed summaries and accept organization requests |
| Login and registration | Staff auth API only | No | None | Partner application, approval, activation and role check |
| Partner portal | No | No | None | Profile, request history, events, resources and impact |
| Privacy, impact and contact | Aggregate API only | No | None | Consent information, reviewed stories, update feed and contact form |

Follow the [reference](https://hopecancerresources.org/) for the transparent hero navigation, compact sticky header, disclosure menus, blue pill actions, overlapping band, editorial sections, image cards and footer. Sauti uses its own brand, illustrative imagery, locally bundled Outfit and DM Sans, a desktop photo transition with a persistent pause setting in the accessibility menu and a still hero for small screens, data saving and reduced motion. No photograph documents participation. Jangwani is a possible pilot school. Publication requires agreement. No student registration or school dashboard is exposed here.

## Run and verify

Use [backend setup](../backend/README.md) with a disposable database. Apply Alembic through 018. In frontend use Node 22, run `npm ci --ignore-scripts`, then `npm run dev:web`. Visit the URL printed by Vite. API paths below use /api/v1. Use synthetic adult details, never child records. Review [the generated contract](openapi.json) for fields. Run `npm run generate && npm run build:web && npm run build:events && npm run build:offline && npm test`. Serve frontend/public as /srv with backend/ops/Caddyfile. The root loads site/index.html and /web-assets maps to site/web-assets. Leave /events/ separate. Never ship a build made with --mode preview as the connected client.

## 2. Layout

Files include frontend/website/main.tsx, style.css, shared.tsx, index.html and frontend/vite.web.ts. On /#/ scroll down and back. Use Tab, Escape, the mobile menu, SW/EN, large text and contrast. Confirm preferences survive reload. Check keyboard focus on route changes and reduced-motion mode. Open the Programs, Get involved and About menus before and after scrolling. Each desktop panel spans the viewport with small margins. At 1080 pixels and below open the full-screen menu and check that each navigation label fits within the viewport. Use touch to reach a program and About the founder in both languages. Verify Our values and How it started land below the sticky bar. The contact area above the footer uses the same adult consent and POST /public/contact as the standalone form.

For a repeatable browser test, build the connected website, install Python Playwright and its Chromium browser in a test environment, and from backend run `PYTHONPATH=. python ops/browser_public.py`. Use a fresh migrated DATABASE_URL ending in _test. Set CHROMIUM_PATH only if supplying your own Chromium executable. The test submits a synthetic adult contact to the local service, checks its receipt, opens desktop and mobile menus and covers Swahili high contrast, large text and reduced motion at 320, 390 and 768 pixels.

## 3. Home, programs and ages

In frontend/website/pages.tsx check /#/, /#/programs and each linked detail. Verify 6–9 is teacher and parent led with no app access, 10–12 is upper primary and 13–19 is the secondary focus. Confirm hero and school CTAs. Home reads GET /public/events. Check empty state, network error and retry.

## 4. Schools, partners and visits

Files include pages.tsx, portal.tsx, backend/app/modules/outreach.py, backend/migrations/versions/018_public_partners.py and backend/tests/test_outreach.py. On /#/schools, /#/partners and /#/events submit POST /public/pilot-applications, /public/partnership-inquiries and /public/event-requests. Test missing consent and invalid phone before a valid submission. Check a real receipt against GET /admin/outreach in a separate authorized session. Review via PUT /admin/outreach/{request_id}.

For GET /public/events and /public/events/{visit_id}, use a future event approved by its school's teacher. A different administrator from the event creator must check permissions and write fresh EN/SW copy via PUT /admin/public-events/{event_id}. Omit names, exact venues, contacts, school identifiers and case information from both languages. Verify confirmed features, local time and host, support or join requests. Confirm edits invalidate the published revision and DELETE withdraws it. No public RSVP or attendance records.

## 5. Partner access

Files include portal.tsx, shared.tsx, outreach.py, onboarding.py, organizations.py and safety.py. Visit /#/partner while signed out and check the login redirect. Submit /#/register via POST /public/partner-applications. Confirm the submission alone cannot sign in. Verify an adult and organization independently before POST /admin/outreach/{request_id}/invite. Transfer the single-use invitation securely to that contact, never in the URL. Open /#/login?activate=1, enter code and new password, enroll an authenticator and confirm its code. This calls POST /auth/invitations/setup and /auth/invitations/confirm. Use POST /auth/login and verify GET /partner/profile. The token stays in memory. Refresh requires another login.

Edit region via PATCH /partner/profile. Verified name and type are locked. Submit an inquiry with POST /partner/requests and a visit via POST /partner/event-requests. Check GET /partner/requests with a second partner account and confirm isolation. Anonymous public submissions are never linked by matching email. Test GET /partner/resources and download a program brief. Check the impact feed. Log out via POST /auth/logout and verify the old token fails. Ensure neither school membership nor a welfare assignment is issued to a stakeholder.

## 6. About, privacy, stories and contact

Check /#/about, /#/privacy, /#/privacy-policy, /#/terms-of-use, /#/stories and /#/contact in both languages. Verify the legal links in the About menu, footer, adult intake forms and sign-in page. Both new pages explain permission for adult photographs and the fictional AI-generated imagery depicting children. The privacy notice does not assert legal compliance or a deployed pilot. Contact uses POST /public/contact. No send confirmation should appear on network failure. Stories and updates use GET /public/stories and /public/updates. Impact uses GET /public/impact. Only reviewed aggregate results belong here. Create a consent-checked draft via POST /admin/articles, inspect GET /admin/articles/{article_id} and have a different reviewer PUT /admin/articles/{article_id}?publish=true. Revoke with publish=false. GET /public/resources is also available. Approved text resources appear under partner downloads.

## Release dependencies

No outstanding API stub for the scoped forms. Supply verified contact channels, team details, approved concept note and safeguarding materials before advertising their availability. Do not seed fake testimonials, impact numbers or events. Check live delivery separately, perform keyboard, screen-reader and low-end Android tests and complete the [release checklist](release.md) before a real pilot. Unmerged migrations from other work must use a new revision after 018.


## Public and stakeholder readiness, 31 December 2026

| Area | Implementation | Remaining for live use |
|---|---|---|
| Public school page | Bilingual requirements, pilot application and real POST /public/pilot-applications, verified receipt | A school must agree to participate. Review applications and create verified school membership through authorized admin APIs. |
| Public partner page | Partnership inquiries, registration, visit request and contact forms persist encrypted payloads, return real receipts | Verify organization and adult contact, arrange approved contact channels. |
| Stakeholder portal | Invitation-based activation, MFA, sign-in/logout, own organization profile, own request history, upcoming visits, support requests, program briefs and published resources/impact | Publish approved concept note, formal safeguarding policy, verified impact and approved visit summaries. |
| Internal school client | Separate /events/ client connects events, roster, support, safeguarding, early years, learner enrollment and learning screens to backend. Student voice and full school-management/reporting interfaces require further frontend work. | Complete role-specific dashboards, test on actual school devices, confirm permissions and connectivity. Stakeholder accounts do not grant school records access. |
| Administration | Protected review, verification, invitation, school assignment, publication and reports APIs exist. A limited school-access screen is present in the separate events client. | Full administrator dashboard and daily operational review process remain. |
| Production | Development builds and disposable PostgreSQL tests; owner-only static preview has network requests disabled | Production hosting, verified communications, approvals, privacy review, retention schedule, media records and safeguarding readiness. |

The public legal pages use the [Personal Data Protection Act, 2022](https://pdpc.go.tz/documents/3/PERSONAL_DATA_PROTECTION_ACT_2022.pdf?download=1) and [PDPC guidance on individual rights](https://pdpc.go.tz/data-subject-rights/) as references. Section 30 addresses sensitive personal data and minors. The prototype's learner enrollment schema currently recognizes only parent consent for ages 6–9 and school consent for ages 10–19. That schema and its renewal workflow do not establish the legally required additional authorization for minors aged 10–17 or distinguish individual adult consent for 18–19. Resolve consent recording and verification before enrolling real learners, including the mixed 13–19 age band. Review the notices with qualified Tanzanian data protection and safeguarding advisers, confirm controller responsibilities, data retention and provider/transfer arrangements, and maintain actual image permissions. The published pages describe the intended rules and do not certify compliance.

## Inclusive programme release
The public website now presents Haki Yangu, Sauti Yangu and Sauti Access inclusively for boys and girls, with Akiba ya Dada as a private menstrual-support component. Previous detail links are preserved as aliases. A sample trusted-partner slider appears directly beneath the homepage hero age band; it contains generic partner categories rather than actual organizations. Its motion can be paused and is disabled for reduced-motion users. Reach figures come from `GET /public/reach`; nothing is fabricated in a disconnected preview. The partner portal uses the scoped opportunities and commitments routes, with verified organization linkage and atomic pledge allocation. See [inclusive programme architecture](inclusive-programmes.md).
