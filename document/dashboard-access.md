# Account access and dashboards

## Start a connected development site

Use the [backend local stack](../backend/README.md#local-stack) to create a private environment file and start PostgreSQL, migrations and FastAPI. Confirm that the API is ready on port 8000. For a new installation, provision the first operator from the backend directory using a private terminal.

```sh
docker compose run --rm migrate python -m app.provision operator --admin
```

In a second terminal, from the repository root, run the following with Node 22 or newer.

```sh
cd frontend
npm ci --ignore-scripts
npm run dev:web
```

Open the printed local URL. **Sign in** opens one adult login form. Vite forwards requests to FastAPI. For a hosted installation, build with `npm run build:web` and follow [operations](operations.md) to serve the site and API on the same HTTPS origin. The static preview build disables submissions. It has no database or active accounts.

## Choose the right route

| Account | How to start | What opens after sign-in |
| --- | --- | --- |
| NGO, ministry, company, donor, community or school representative | `/#/register` | Partner profile, inquiries, event support, resources, impact, assigned needs and pledges |
| School staff | `/#/register?as=school` | Verified school needs and inventory, with role-specific actions |
| Trained focal teacher | School account plus separate assignment | Learner access, votes, suggestions, private support, visits, safeguarding and early years |
| Assigned welfare officer | Verified staff invitation and welfare assignment | Assigned safeguarding work and notifications |
| NGO coordinator | Verified staff invitation and coordinator membership | Assigned opportunities, commitments and authorized visits |
| Student aged 10–19 | One-time matron link, no account | A single feedback form, approved ballot or private pad request |
| Guardian for a child aged 6–9 | School-issued guardian credentials at `/#/login` | Early years, learning and notifications |

A representative applying as a stakeholder has partner access only. Use the school staff application for school duties. The `POST /api/v1/auth/workspace-login` endpoint verifies credentials and resolves the assignment and the browser opens the corresponding dashboard. Sessions live in memory. Sign out after use, especially on shared school devices. A page reload requires a fresh sign-in.

## Approve an adult

All API paths below start with `/api/v1`. For local development, use the API documentation at http://127.0.0.1:8000/docs. Sign in at `POST /auth/login` and authorize with the operator bearer token. Keep tokens, invitation codes and authenticator keys out of URLs, logs and tickets.

1. Review `GET /admin/outreach`. Match the registration reference, verify the institution and adult through a trusted channel, and confirm their duties. An application receipt alone grants no permissions.
2. For a partner application use `POST /admin/outreach/{request_id}/invite` with a unique username and verified_adult_and_organization set to true. Verify and link the organization through `PUT /admin/stakeholders/{partner_id}/organization` before sharing school needs.
3. For a school application, look up the school in `GET /organizations`. If necessary create it with `POST /organizations` using kind school, name, district and mode (day, boarding or mixed). Verify it using `PUT /organizations/{org_id}/verification?verified=true`. Use `POST /admin/outreach/{request_id}/school-invite` with username, school_id, role (head, teacher, matron or safeguarding) and verified_adult_and_school set to true. The new endpoint requires database revision 021.
4. Send the single-use invitation privately to the verified adult. It expires after 24 hours. Choose **Activate invitation**, enter the code and a new password, save the username and add the private key to an authenticator. Confirm with the six-digit code. Sign in with username, password and an authenticator code.
5. For a separately verified, trained female focal teacher, assign the eligible school member through `PUT /admin/schools/{school_id}/focal`. Use `PUT /admin/schools/{school_id}/welfare` for an independently verified welfare officer. A general community stakeholder account cannot be used as a caseworker account.

## Share a single activity

Open **School dashboard → Learner consent**. For ages 6–9, check parent consent and give the guardian their credentials privately. For ages 10–19, confirm consent and willingness to participate. The school records a coded profile without issuing credentials via `POST /organizations/{org_id}/participants`. Reuse that profile for subsequent activities.

A verified matron assigned as the school focal person opens **Participation links**, selects a code and chooses feedback, pads or a poll approved by a separate reviewer. Use `GET /organizations/{org_id}/participation-polls` to list open polls. `POST /organizations/{org_id}/participation-links` returns a 15-minute secret once. Copy the URL privately to one learner. Never send a link to a group. Sign out and use a separate browser session before handing over a shared device.

The link keeps its token in the URL fragment. The child page posts it in the body to `/participation/inspect` and `/participation/submit`. The server rechecks consent, school, staff assignment and poll validity before accepting one response. A replacement invalidates the prior link of the same activity for that learner. Votes use a separate eligibility claim and aggregate counters. Pad requests retain a learner code for private follow-up. Legacy school portal endpoints remain for existing integrations. New student participation does not require those credentials.

Apply migration 022 before deploying this client. For testing, issue a link, open it separately, submit once, then confirm that a second submission is rejected. Repeat with withdrawn consent and a closed poll.

Use synthetic information during testing. Resolve the [age-specific consent and safeguarding checks](public-website.md#public-and-stakeholder-readiness-31-december-2026) before enrolling real learners.

## Verify the workflows

Build the production web client first. In the [disposable backend test environment](../backend/README.md#native-development-and-ci), install the Playwright Python package and point CHROMIUM_PATH at a Chromium executable.

```sh
python -m pytest -q tests/test_dashboard_access.py tests/test_dashboard_browser.py
```

The browser test serves the production assets to Chromium and forwards requests to the real FastAPI test client and isolated PostgreSQL database. It checks registration, activation, roles, mobile layout, navigation, learner enrollment, redirects and sign-out. The browser test skips when CHROMIUM_PATH is unset. No permanent test users or default passwords are distributed.

## Verify an adult identity

Run migration 023 before serving the new client. Provide a stable SMS_PHONE_KEY of at least 32 random characters for identity matching and the existing ENCRYPTION_KEY for sealed challenges. Changing the matching key requires a binding migration. Keep secrets out of browser builds. Existing accounts can use **Use username**. An email match alone never links a new identity to an existing account.

Production keeps the API on its internal network by default. Add only the necessary Compose overrides to the normal deployment command. Limit outbound traffic to the selected providers.

- For Google, add `-f compose.identity.yaml` after `-f compose.production.yaml`. Set GOOGLE_CLIENT_ID to the OAuth web client ID and register the exact HTTPS origin in Google Cloud. The browser uses Google Identity Services. The API checks the signed token, audience, issuer, verified email and one-time nonce. No Google client secret is used.
- For codes, add `-f compose.codes.yaml`. This mounts the NEXT-SMS and SMTP secrets on the API. Enable VERIFICATION_SMS or VERIFICATION_EMAIL only for approved delivery channels. SMS requires live SMS_MODE, SMS_LIVE_APPROVED, the NEXT-SMS sender and token. Email requires live EMAIL_MODE, EMAIL_LIVE_APPROVED and the SMTP host, TLS port, username, password and sender. Verification uses separate daily counters subject to SMS_DAILY_LIMIT and EMAIL_DAILY_LIMIT. Allow for both these counters and background delivery in provider budgets.

Test with synthetic adult details in staging. From either entry page, choose Google or request a code. POST /auth/challenge and POST /auth/verify produce a one-use application ticket for a new identity. Complete the contact and institution fields within five minutes. POST /auth/apply locks the verified contact and submits the application for review. Repeat sign-in before approval to check pending status. After operator approval, activate the private invitation as described above. Sign in with the same provider and supply the authenticator code to POST /auth/complete. Only an active, assigned account can enter a workspace.

## Check notifications

Open the bell, switch between all, unread and read, then open the full inbox. Search the list, change categories, expand a row and check the unread count. Mark the page read and reopen it. A later change of status should make that request unread again. Check English and Swahili on a phone. Dates use Africa/Dar_es_Salaam.

Partner inboxes use GET /partner/notifications and PUT /partner/notifications/read. Each page contains up to 50 current request statuses for the signed-in partner. Filters, counts and bulk actions apply to that page. School, guardian and coordinator inboxes use the existing event notification and individual read routes. Test access and read receipts with separate accounts using `python -m pytest -q tests/test_identity.py` in the disposable backend environment.

## Role-specific home screens

The sign-in service chooses the workspace. The partner profile supplies the organization type. Staff tools use verified memberships and the permissions returned by `/events/context`. These views reuse the existing [API contract](openapi.json) under `/api/v1`. Display order and query parameters never grant permissions.

| Account | Starting view | Manual check |
|---|---|---|
| NGO | Open needs, five-week demand and pledge coverage | Open a verified need and check its unallocated quantity. |
| Government | District comparison and published reach | Expand a district and compare open requests with those shared with this office. |
| Donor | Pledge delivery progress and upcoming needs | Select a need. It should appear first in the current grid if still available. |
| Community | Calendar with access arrangements and local feedback | Open a visit, check access features and find the host or join form. |
| School representative | School contact, applications and visit requests | Check the application status. Learner tools should be absent. |
| Coordinator | Outstanding deliveries by date, overdue totals and new opportunities | Select a partner organization and open its pledges. Event creation requires permission. |
| Matron | Stock and incoming deliveries, or participation and consent for a designated focal matron | Check both assignments. Only a focal matron can issue single-use participation links for eligible learners at the assigned school. |

### Data boundaries

- Partner views use their own profile, requests, opportunities and commitments, plus public events and published results. A school representative is a partner. School staff access requires a separate assignment.
- District figures count requests on the first page of shared opportunities (up to 50). They do not measure all district needs. The reach figures come from a separate published snapshot.
- Staff shortcuts prioritize existing organization choices. The API independently checks access. The home screens omit learner identities and case details.

### Regression checks

Open `#/login` and `#/register` in English and Kiswahili. Check that the wordmark leads home. At 360 and 1280 pixels, verify the title clears the navigation and the main action stays visible. Check each row above using approved test accounts. Sign out between roles and verify protected URLs return to login. The optional Chromium suite in `backend/tests/test_dashboard_browser.py` exercises the production build against a disposable database.
