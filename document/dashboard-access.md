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

Open the printed local URL. **Sign in** opens the account selector. Vite forwards requests to FastAPI. For a hosted installation, build with `npm run build:web` and follow [operations](operations.md) to serve the site and API on the same HTTPS origin. The static preview build disables submissions. It has no database or active accounts.

## Choose the right route

| Account | How to start | What opens after sign-in |
| --- | --- | --- |
| NGO, ministry, company, donor, community or school representative | `/#/register` | Partner profile, inquiries, event support, resources, impact, assigned needs and pledges |
| School staff | `/#/register?as=school` | Verified school needs and inventory, with role-specific actions |
| Trained focal teacher | School account plus separate assignment | Learner access, votes, suggestions, private support, visits, safeguarding and early years |
| Assigned welfare officer | Verified staff invitation and welfare assignment | Assigned safeguarding work and notifications |
| NGO coordinator | Verified staff invitation and coordinator membership | Assigned opportunities, commitments and authorized visits |
| Student aged 10–19 | School-issued credentials at `/#/login?as=student` | Learning, polls, suggestions, private support, safety reports, events and notifications |
| Guardian for a child aged 6–9 | School-issued guardian credentials at the same link | Early years, learning and notifications |

A representative applying as a stakeholder has partner access only. Use the school staff application for school duties. The sign-in choice controls the fields and instructions. The API determines permissions and the browser opens the corresponding dashboard. Sessions live in memory. Sign out after use, especially on shared school devices. A page reload requires a fresh sign-in.

## Approve an adult

All API paths below start with `/api/v1`. For local development, use the API documentation at http://127.0.0.1:8000/docs. Sign in at `POST /auth/login` and authorize with the operator bearer token. Keep tokens, invitation codes and authenticator keys out of URLs, logs and tickets.

1. Review `GET /admin/outreach`. Match the registration reference, verify the institution and adult through a trusted channel, and confirm their duties. An application receipt alone grants no permissions.
2. For a partner application use `POST /admin/outreach/{request_id}/invite` with a unique username and verified_adult_and_organization set to true. Verify and link the organization through `PUT /admin/stakeholders/{partner_id}/organization` before sharing school needs.
3. For a school application, look up the school in `GET /organizations`. If necessary create it with `POST /organizations` using kind school, name, district and mode (day, boarding or mixed). Verify it using `PUT /organizations/{org_id}/verification?verified=true`. Use `POST /admin/outreach/{request_id}/school-invite` with username, school_id, role (head, teacher, matron or safeguarding) and verified_adult_and_school set to true. The new endpoint requires database revision 021.
4. Send the single-use invitation privately to the verified adult. It expires after 24 hours. Choose **Activate invitation**, enter the code and a new password, save the username and add the private key to an authenticator. Confirm with the six-digit code. Sign in with username, password and an authenticator code.
5. For a separately verified, trained female focal teacher, assign the eligible school member through `PUT /admin/schools/{school_id}/focal`. Use `PUT /admin/schools/{school_id}/welfare` for an independently verified welfare officer. A general community stakeholder account cannot be used as a caseworker account.

## Issue learner access

In **School dashboard → Learner access**, the focal teacher selects the school and age band, verifies the required consent and enters its expiry. For ages 6–9 confirm parent or guardian consent and give the credentials to the guardian. For ages 10–19 confirm school consent and learner participation. Give the credentials privately to the student. The credentials appear once. Use the school reset or revocation controls if access changes.

Use synthetic information during testing. Resolve the [age-specific consent and safeguarding checks](public-website.md#public-and-stakeholder-readiness-31-december-2026) before enrolling real learners.

## Verify the workflows

Build the production web client first. In the [disposable backend test environment](../backend/README.md#native-development-and-ci), install the Playwright Python package and point CHROMIUM_PATH at a Chromium executable.

```sh
python -m pytest -q tests/test_dashboard_access.py tests/test_dashboard_browser.py
```

The browser test serves the production assets to Chromium and forwards requests to the real FastAPI test client and isolated PostgreSQL database. It checks registration, activation, roles, mobile layout, navigation, learner enrollment, redirects and sign-out. The browser test skips when CHROMIUM_PATH is unset. No permanent test users or default passwords are distributed.
