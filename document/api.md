# Frontend integration guide

Use [openapi.json](openapi.json) in Postman or an OpenAPI client. The [endpoint index](endpoints.md) lists every route, request and successful result. All examples use invented data. Dates are illustrative. Use today's Dar es Salaam date for inventory and future dates for commitments.

## Transport and errors

The local origin is http://127.0.0.1:8000 with base path /api/v1. Health probes use /health and /ready. Dates are YYYY-MM-DD and timestamps include a timezone. Send application/json. Reject unexpected fields client-side. UUIDs are strings. A no-result list is an empty array.

Every response carries X-Request-ID. A failure has the shape `{"code":"invalid_input","request_id":"..." }`. Log only the request ID, response status and operation. Translate codes for users. Never store entire responses as analytics.

| HTTP | Client action |
|---|---|
| 401 | Clear the session. Sign in again. Pause pending sync. |
| 403 | Check role and active organization. Do not retry silently. |
| 404 | Hide unavailable resources. The server also hides unrelated schools. |
| 409 | Re-read the resource and reconcile with the operator. Never generate a new key automatically. |
| 422 | Review fields, identifiers, dates, role or quantity. |
| 429 | Delay retries. Login permits eight attempts per username per five-minute window. |
| 500 / 503 | Display request ID. Retry reads or explicitly idempotent writes with bounded backoff. |

## Staff and organization setup

1. Sign in with POST /auth/login using username, password and a current six-digit otp string. Use `Authorization: Bearer <access_token>`. The token expires in 30 minutes. Refresh replaces the previous token. Never put a bearer, kiosk pass or receipt in a URL. Logout revokes the session.
2. GET /auth/me returns the current identity. GET /organizations returns accessible organizations and per-organization role. An administrator may see a null role. Never assume an administrator is a school operator.
3. An administrator creates a school using `{"name":"Sample School","kind":"school","district":"Ilala","mode":"mixed"}`. For an NGO, use kind ngo and omit mode. Independently verify the institution before PUT /organizations/{org_id}/verification?verified=true.
4. Assign an existing staff UUID with PUT /organizations/{org_id}/members using `{"staff_id":"<uuid>","role":"matron"}`. Repeat for a different head. Only a coordinator can operate an NGO. Re-fetch membership on each login.

In the rest of the guide, organizational calls are relative to /api/v1/organizations/{org_id}. For each operation requiring Idempotency-Key send a UUID v4 in that header. Generate it once per user intent and preserve it across network failures. A replay by the same authorized operator returns the original result. Reusing the key with different content returns 409. Read fresh state after an acknowledgement.

## School supply workflow

| Actor | Call | JSON or result |
|---|---|---|
| Matron | POST /inventory/movements | `{"kind":"opening","day":"2026-12-30","units":240}` |
| Matron | POST /inventory/movements | Use issue or loss with a positive quantity. Changes are chronological. |
| Matron | POST /inventory/close-day | `{"day":"2026-12-30","open":true,"unmet":5}`. Close after all movements. A closed service must have zero demand. |
| School | GET /inventory/balance | stock, movement count version and last_close. |
| School | GET /inventory/forecast?horizon=14&lead=5&buffer=2 | Handle review before displaying estimates. |
| Matron | GET /partners | Choose a verified partner in the school district. |
| Matron | POST /needs | `{"kind":"pads","topic":"supplies","units":320,"due":"2027-01-12","partners":["<ngo UUID>"]}` |
| Head | POST /needs/{need_id}/approve | No body. The creator cannot approve. |
| NGO coordinator | GET /opportunities | Use the NGO organization ID. Only approved, invited opportunities are visible. |
| NGO coordinator | POST /opportunities/{need_id}/pledges | `{"units":120,"eta":"2027-01-08"}`. Retry with the same key. |
| Matron | POST /pledges/{pledge_id}/receipts | `{"units":60,"reference":"<delivery UUID>"}`. Keep the same delivery reference for retries. |
| Head or coordinator | GET /impact/school or /impact/partner | Private aggregates scoped to the current institution. |

A pledge reserves need without changing physical stock. A verified receipt increases the ledger once. Expired commitments release undelivered units. Review late deliveries manually. In this pilot one unit is one pad. Workshops use kind workshop, topic hygiene, access or rights, units 1. A pledge proposes the visit date. Obtain separate human clearance and supervision before a visit. The head records completion on the agreed date. The API does not clear visitors.

## Lessons and feedback

Use GET /api/v1/packs/sw?audience=14-17 or POST /api/v1/rights/search with `{"audience":"14-17","locale":"sw","query":"kusikilizwa"}`. Render approved text as text. Respect expiry, language, audience and source. Media entries are metadata only. Verify file size and SHA-256 before caching a cleared asset. No student login or persistent age record is needed.

Administrators draft lessons and a different administrator approves each through /lessons/{lesson_id}/approval?approved=true. Withdrawing a lesson removes it from new downloads. Invalidate stale packs on reconnection.

A head or teacher issues one POST /passes per session. Transfer just the short-lived pass into a separate kiosk. POST /api/v1/voice with `{"token":"<pass>","category":"access"}` returns a new receipt token. Show it once and clear the kiosk. POST /api/v1/voice/status with the receipt in the body. Head or safeguarding staff review GET /voice and PUT /voice/{item_id} with `{"stage":"planned","action":"repair"}`. This is for ordinary suggestions. Display a verified independent human help route separately. Never solicit abuse descriptions here.

## Assessment and offline sync

A teacher or head sends POST /assessments with a stable key and aggregate answers. An assessment with 40 attempted, 26 correct and eight skipped has a 35% gap. Zero attempted yields null. Online and offline writes share the same deduplication rule.

POST /sync requires the same signed-in educator and school. Each command contains its own persistent key. A real client creates the timestamp at capture. The example uses field placeholders.

```json
{
  "actor": "<staff UUID>",
  "organization": "<school UUID>",
  "commands": [{
    "key": "<command UUID>",
    "created_at": "<ISO timestamp with timezone>",
    "assessment": {
      "batch": "<batch UUID>", "phase": "baseline", "topic": "hygiene",
      "attempted": 40, "correct": 26, "skipped": 8
    }
  }]
}
```

Send at most 25 commands per batch. Delete only acknowledged entries. Hold conflicts and expired entries for human reconciliation. The permitted window is 48 hours with five minutes of clock skew. Do not queue individual feedback, SMS details, approvals, deliveries or authentication offline.

## Messaging and reporting

Only admins may simulate /api/v1/sms operations. Supply invented UUIDs for endpoint and proof, a topic and an expiry. A different administrator must confirm. ACHA and STOP are repeatable. Simulate reserves one slot per active subscriber per day. The demo sends nothing and never needs a telephone number. Real enrollment, guardian verification, two-way callbacks and provider integration are deferred.

GET /api/v1/public/impact exposes approved card count, retrieval time and unpublished outcomes. Display an unpublished state when outcomes are null. Do not display zero beneficiaries or expose private activity.
