# NEXT-SMS integration and safeguarding

The API and background worker share PostgreSQL. The API does not send during enrollment. The worker uses the official NEXT-SMS v2 Bearer-token integration over HTTPS, with certificate validation, bounded timeouts and no redirects. It uses the Dar es Salaam calendar, daily cap and quiet-hour setting. A contact/day unique constraint and stable delivery UUID prevent repeated reservations. A timeout or lost response is treated as uncertain and reconciled using reports or reference lookup rather than blindly resending.

| Mode | Effect |
|---|---|
| disabled (default) | No external messaging requests. |
| test | Free NEXT-SMS test endpoint; substitutes the configured operator-owned test number, never the enrolled household's number. Use a disposable database. |
| live | Requires explicit operational approval, verified sender, carrier token, valid consent, reviewed templates and support coverage. Real charges may apply. |

## Enrollment

Boarding learners use the school kiosk and supervised education; no personal phone is required. For day learners, an administrator verifies the guardian relationship and issues a one-time join invitation through a trusted school or NGO channel. The adult chooses age band, Kiswahili/English, MTOTOHAKI (rights), HEDHIELIMU (hygiene), and a safe recipient number. Basic phones receive texts. If the household lacks a smartphone, a trusted operator may assist.

| Path under /api/v1/messaging | Workflow |
|---|---|
| POST /join-invitations | Admin privately hands a 48-hour secret to a verified adult. |
| POST /join | Adult/guardian submits token, consent declarations, phone, topics and age band. Returns pending ID and private withdrawal code. |
| POST /contacts | Assisted registration with external documented proof reference, recipient relationship, assent and expiry. |
| POST /contacts/{id}/review | Different admin independently verifies external evidence before activation. Guardian declaration alone is not verification. |
| GET /contacts | Lists state, locale, age band, topics; no raw number, proof or withdrawal code. |
| PUT /contacts/{id}/renew | Fresh verified proof, expiry and withdrawal code; returns pending. |
| POST /contacts/{id}/pause | Suspend delivery. |
| POST /opt-out | Authorized operator handles ACHA/STOP by phone. |
| POST /withdraw | Household submits its private withdrawal code. |
| POST /inbound/opt-out | Authenticated generic gateway adapter accepts X-Gateway-Token, phone and ACHA/STOP. Cannot enroll. |
| DELETE /join-invitations/{id} | Cancel an unused invitation. |

For minor recipients require verified guardian authorization and learner assent; 18–24-year-olds consent directly. Do not infer disability, menstrual status or pregnancy from a number, and do not enroll an unsafe shared number. Consent proof references a protected record held by an authorized partner, never a student register. Expired consent cannot receive messages. Withdrawals clear encrypted numbers and retain a dedicated HMAC suppression entry. Permanent opt-outs cannot be ordinarily reactivated. Renewal replaces the withdrawal code. Do not store secrets in URLs.

## Content and delivery

1. Draft and independently approve a lesson through /lessons. Create a short plain SMS body with /templates and authorize it using PUT /templates/{id}?approved=true as a separate admin. Check age, privacy, language, wording and legal/health accuracy. The maximum single-message length is 160 conservative GSM characters including opt-out instructions. No personal cycle reminders.
2. Worker selects active, current, age-, language- and topic-matched contacts and templates. At most one per contact/day in the EAT send hour, subject to global budget. A distinct template is selected once unless cancelled before transmission; investigate rejections manually.
3. GET /deliveries shows accepted, delivered, unknown, failed, rejected, cancelled or tested. Acceptance is not handset delivery, and delivery does not prove reading.
4. POST /nextsms/callback authenticates the documented body token, messageId and status. Duplicate/out-of-order reports cannot downgrade terminal state. Polling /api/v2/reports by messageId or /api/v2/logs by reference reconciles uncertain results. Long IDs are stored as exact text, never floats.
5. STOP prevents future sends and clears ciphertext. A carrier request already in flight may still complete. Carrier DND suppresses delivery. Every text includes an ACHA/STOP call instruction to a staffed line. An alphanumeric sender may be one-way. The generic inbound adapter is not evidence of two-way NEXT-SMS availability; confirm inbound service, contract, callback schema and number before advertising reply STOP.

## Configuration and release checklist

Keep secrets outside Git. Generate separate Fernet keys for staff and SMS contact encryption, a stable random SMS_PHONE_KEY (at least 32 characters), and independent callback/inbound secrets. Do not rotate the suppression key without a reviewed migration. Configure the actual NEXT-SMS API token, approved sender ID (case-sensitive), staffed Tanzanian SMS_STOP_NUMBER, operator-owned NEXTSMS_TEST_RECIPIENT (international digits), SMS_HOUR and SMS_DAILY_LIMIT. SMS_LIVE_APPROVED must stay false until sign-off. The Compose API does not receive the outbound carrier token.

Start with SMS_MODE=test using a disposable database and the operator's own test number. Run the messaging profile only after configuring secrets:

    docker compose --profile messaging up -d --build
    docker compose logs sms-worker

On a safeguarding or provider incident:

    docker compose stop sms-worker

Never enter real credentials into GitHub, a PR, screenshots, chat or synthetic tests. Provision TLS, restrict callback ingress and enforce rate limits. Confirm the exact callback and reporting behavior against the actual provider account; verify sender approval, prices, wallet balance, and support coverage separately. Obtain school and guardian authorization, review lesson materials and complete a limited consenting-adult delivery test before involving minors. Monitor uncertainty, failures, consent expiry and stop turnaround. Back up encryption keys separately and rehearse restoration.

Reference: [NEXT-SMS official API documentation](https://www.nextsms.co.tz/api-docs).
