# Endpoint index

See [the integration guide](api.md) for roles and examples and [OpenAPI](openapi.json) for field constraints, bodies, headers and error responses.

| HTTP | Route | Input | Success | Session |
|---|---|---|---|---|
| GET | `/health` | – | 200 Health | Public |
| GET | `/ready` | – | 200 Health | Public |
| POST | `/api/v1/auth/login` | Login | 200 Token | Public |
| GET | `/api/v1/auth/me` | – | 200 Staff | Staff |
| POST | `/api/v1/auth/logout` | – | 200 OK | Staff |
| POST | `/api/v1/auth/refresh` | – | 200 Token | Staff |
| GET | `/api/v1/organizations` | – | 200 Accessible[] | Staff |
| POST | `/api/v1/organizations` | Organization | 201 Info | Staff |
| PUT | `/api/v1/organizations/{org_id}/verification` | verified | 200 OK | Staff |
| PUT | `/api/v1/organizations/{org_id}/members` | Member | 200 OK | Staff |
| DELETE | `/api/v1/organizations/{org_id}/members/{staff_id}` | – | 200 OK | Staff |
| POST | `/api/v1/organizations/{org_id}/inventory/movements` | Movement, Idempotency-Key | 201 Balance | Staff |
| GET | `/api/v1/organizations/{org_id}/inventory/movements` | limit, offset | 200 Entry[] | Staff |
| GET | `/api/v1/organizations/{org_id}/inventory/balance` | – | 200 Balance | Staff |
| POST | `/api/v1/organizations/{org_id}/inventory/close-day` | Close, Idempotency-Key | 200 OK | Staff |
| GET | `/api/v1/organizations/{org_id}/inventory/forecast` | horizon, lead, buffer | 200 Estimate or Review | Staff |
| POST | `/api/v1/organizations/{org_id}/needs` | Request, Idempotency-Key | 201 ID | Staff |
| GET | `/api/v1/organizations/{org_id}/needs` | – | 200 Need[] | Staff |
| GET | `/api/v1/organizations/{org_id}/partners` | – | 200 PartnerSummary[] | Staff |
| POST | `/api/v1/organizations/{org_id}/needs/{need_id}/approve` | – | 200 OK | Staff |
| GET | `/api/v1/organizations/{org_id}/opportunities` | – | 200 Need[] | Staff |
| POST | `/api/v1/organizations/{org_id}/opportunities/{need_id}/pledges` | Offer, Idempotency-Key | 201 ID | Staff |
| GET | `/api/v1/organizations/{org_id}/pledges` | – | 200 Pledge[] | Staff |
| GET | `/api/v1/organizations/{org_id}/commitments` | – | 200 Pledge[] | Staff |
| POST | `/api/v1/organizations/{org_id}/pledges/{pledge_id}/receipts` | Delivery, Idempotency-Key | 201 ID | Staff |
| POST | `/api/v1/organizations/{org_id}/visits/{pledge_id}/complete` | – | 200 OK | Staff |
| POST | `/api/v1/organizations/{org_id}/passes` | – | 201 AccessCode | Staff |
| POST | `/api/v1/voice` | Feedback | 201 AccessCode | Public |
| POST | `/api/v1/voice/status` | Ticket | 200 Status | Public |
| GET | `/api/v1/organizations/{org_id}/voice` | – | 200 Item[] | Staff |
| PUT | `/api/v1/organizations/{org_id}/voice/{item_id}` | Status | 200 Status | Staff |
| POST | `/api/v1/lessons` | Lesson | 201 ID | Staff |
| GET | `/api/v1/lessons/pending` | – | 200 Card[] | Staff |
| PUT | `/api/v1/lessons/{lesson_id}/approval` | approved | 200 OK | Staff |
| GET | `/api/v1/packs/{locale}` | audience, topic | 200 Card[] | Public |
| POST | `/api/v1/rights/search` | Search | 200 Card[] | Public |
| POST | `/api/v1/organizations/{org_id}/assessments` | Batch, Idempotency-Key | 201 Gap | Staff |
| GET | `/api/v1/organizations/{org_id}/assessments` | – | 200 Gap[] | Staff |
| POST | `/api/v1/sms/subscriptions` | Enrollment | 201 State | Staff |
| POST | `/api/v1/sms/subscriptions/{subscription_id}/commands` | Action | 200 State | Staff |
| POST | `/api/v1/sms/simulate` | – | 200 Preview | Staff |
| POST | `/api/v1/organizations/{org_id}/sync` | Upload | 200 Result | Staff |
| GET | `/api/v1/public/impact` | – | 200 Public | Public |
| GET | `/api/v1/organizations/{org_id}/impact/school` | – | 200 Overview | Staff |
| GET | `/api/v1/organizations/{org_id}/impact/partner` | – | 200 PartnerImpact | Staff |
| GET | `/api/v1/admin/audit` | limit, before | 200 Event[] | Staff |
| PUT | `/api/v1/admin/staff/{staff_id}/active` | active | 200 OK | Staff |
