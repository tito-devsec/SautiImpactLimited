# Endpoint index

See [the integration guide](api.md) for roles and examples and [OpenAPI](openapi.json) for field constraints, bodies, headers and error responses.

## API servers

- `/` — Same origin (local development or website proxy)
- `https://api.sautiimpact.org` — Primary production API
- `https://api.sautiimpact.co.tz` — Tanzania production API

Use each route below as written. See the [complete hostname and DNS list](domains.md).

## Routes

| HTTP | Route | Input | Success | Session |
|---|---|---|---|---|
| GET | `/health` | – | 200 Health | Public |
| GET | `/ready` | – | 200 Health | Public |
| POST | `/api/v1/auth/login` | Login | 200 Token | Public |
| GET | `/api/v1/auth/me` | – | 200 Staff | Staff |
| POST | `/api/v1/auth/logout` | – | 200 OK | Staff |
| POST | `/api/v1/auth/refresh` | – | 200 Token | Staff |
| POST | `/api/v1/auth/challenge` | Start | 200 Challenge | Public |
| POST | `/api/v1/auth/verify` | Proof | 200 Verified | Public |
| POST | `/api/v1/auth/apply` | Apply | 201 ID | Public |
| POST | `/api/v1/auth/complete` | Complete | 200 WorkspaceToken | Public |
| GET | `/api/v1/organizations` | – | 200 Accessible[] | Staff |
| POST | `/api/v1/organizations` | Organization | 201 Info | Staff |
| PUT | `/api/v1/organizations/{org_id}/verification` | verified | 200 OK | Staff |
| PUT | `/api/v1/organizations/{org_id}/members` | Member | 200 OK | Staff |
| DELETE | `/api/v1/organizations/{org_id}/members/{staff_id}` | – | 200 OK | Staff |
| POST | `/api/v1/organizations/{org_id}/inventory/movements` | Movement, Idempotency-Key | 201 Balance | Staff |
| GET | `/api/v1/organizations/{org_id}/inventory/movements` | limit, offset | 200 Entry[] | Staff |
| GET | `/api/v1/organizations/{org_id}/inventory/balance` | – | 200 Balance | Staff |
| POST | `/api/v1/organizations/{org_id}/inventory/close-day` | Close, Idempotency-Key | 200 OK | Staff |
| POST | `/api/v1/organizations/{org_id}/inventory/adjustments` | Adjustment, Idempotency-Key | 201 ID | Staff |
| GET | `/api/v1/organizations/{org_id}/inventory/adjustments` | limit, offset | 200 AdjustmentView[] | Staff |
| PUT | `/api/v1/organizations/{org_id}/inventory/adjustments/{adjustment_id}` | approved | 200 AdjustmentView | Staff |
| PUT | `/api/v1/organizations/{org_id}/inventory/calendar` | Calendar | 200 OK | Staff |
| GET | `/api/v1/organizations/{org_id}/inventory/calendar` | – | 200 Calendar[] | Staff |
| GET | `/api/v1/organizations/{org_id}/inventory/forecast` | horizon, lead, buffer | 200 Estimate or Review | Staff |
| GET | `/api/v1/organizations/{org_id}/inventory/forecast/evaluation` | horizon | 200 Experiment or Review | Staff |
| POST | `/api/v1/organizations/{org_id}/needs` | Request, Idempotency-Key | 201 ID | Staff |
| GET | `/api/v1/organizations/{org_id}/needs` | – | 200 Need[] | Staff |
| GET | `/api/v1/organizations/{org_id}/partners` | – | 200 PartnerSummary[] | Staff |
| POST | `/api/v1/organizations/{org_id}/needs/{need_id}/approve` | – | 200 OK | Staff |
| GET | `/api/v1/organizations/{org_id}/opportunities` | – | 200 Need[] | Staff |
| POST | `/api/v1/organizations/{org_id}/opportunities/{need_id}/pledges` | Offer, Idempotency-Key | 201 ID | Staff |
| GET | `/api/v1/organizations/{org_id}/pledges` | – | 200 Pledge[] | Staff |
| GET | `/api/v1/organizations/{org_id}/commitments` | – | 200 Pledge[] | Staff |
| POST | `/api/v1/organizations/{org_id}/pledges/{pledge_id}/receipts` | Delivery-Input, Idempotency-Key | 201 ID | Staff |
| POST | `/api/v1/organizations/{org_id}/pledges/{pledge_id}/resource-receipts` | Delivery-Input, Idempotency-Key | 201 ID | Staff |
| POST | `/api/v1/organizations/{org_id}/visits/{pledge_id}/complete` | – | 200 OK | Staff |
| GET | `/api/v1/organizations/{org_id}/opportunities/{need_id}/school` | – | 200 PartnerSummary | Staff |
| POST | `/api/v1/organizations/{org_id}/needs/{need_id}/cancel` | – | 200 OK | Staff |
| POST | `/api/v1/organizations/{org_id}/commitments/{pledge_id}/cancel` | – | 200 OK | Staff |
| PUT | `/api/v1/organizations/{org_id}/commitments/{pledge_id}/schedule` | Reschedule | 200 OK | Staff |
| PUT | `/api/v1/organizations/{org_id}/visits/{pledge_id}/clearance` | Clearance | 200 OK | Staff |
| GET | `/api/v1/public/events` | offset | 200 PublicVisit[] | Public |
| GET | `/api/v1/public/events/{visit_id}` | – | 200 PublicVisit | Public |
| PUT | `/api/v1/admin/public-events/{event_id}` | PublishVisit | 200 ID | Staff |
| DELETE | `/api/v1/admin/public-events/{event_id}` | – | 200 OK | Staff |
| POST | `/api/v1/public/contact` | Contact-Input | 201 ID | Public |
| POST | `/api/v1/public/pilot-applications` | Application | 201 ID | Public |
| POST | `/api/v1/public/partnership-inquiries` | Application | 201 ID | Public |
| POST | `/api/v1/public/partner-applications` | Application | 201 ID | Public |
| POST | `/api/v1/public/event-requests` | VisitRequest | 201 ID | Public |
| GET | `/api/v1/partner/profile` | – | 200 Profile | Staff |
| PATCH | `/api/v1/partner/profile` | Profile | 200 Profile | Staff |
| GET | `/api/v1/partner/notifications` | offset | 200 RequestNotice[] | Staff |
| PUT | `/api/v1/partner/notifications/read` | Seen | 200 OK | Staff |
| GET | `/api/v1/partner/requests` | offset | 200 RequestSummary[] | Staff |
| POST | `/api/v1/partner/requests` | PartnerRequest | 201 ID | Staff |
| POST | `/api/v1/partner/event-requests` | PartnerRequest | 201 ID | Staff |
| GET | `/api/v1/admin/outreach` | offset | 200 InboxItem[] | Staff |
| PUT | `/api/v1/admin/outreach/{request_id}` | ReviewRequest | 200 OK | Staff |
| POST | `/api/v1/admin/outreach/{request_id}/invite` | Verify | 201 InviteInfo | Staff |
| POST | `/api/v1/admin/articles` | Article | 201 ID | Staff |
| PUT | `/api/v1/admin/articles/{article_id}` | publish | 200 OK | Staff |
| GET | `/api/v1/admin/articles/{article_id}` | – | 200 Article | Staff |
| GET | `/api/v1/public/stories` | – | 200 Published[] | Public |
| GET | `/api/v1/public/updates` | – | 200 Published[] | Public |
| GET | `/api/v1/public/resources` | – | 200 Published[] | Public |
| GET | `/api/v1/partner/resources` | – | 200 Published[] | Staff |
| POST | `/api/v1/admin/outreach/{request_id}/school-invite` | SchoolInvitation | 201 InviteInfo | Staff |
| POST | `/api/v1/organizations/{org_id}/passes` | – | 201 AccessCode | Staff |
| POST | `/api/v1/voice` | Feedback | 201 AccessCode | Public |
| POST | `/api/v1/voice/status` | Ticket | 200 Status | Public |
| GET | `/api/v1/organizations/{org_id}/voice` | – | 200 Item[] | Staff |
| PUT | `/api/v1/organizations/{org_id}/voice/{item_id}` | Status | 200 Status | Staff |
| GET | `/api/v1/organizations/{org_id}/voice/trends` | – | 200 TrendAnalysis | Staff |
| POST | `/api/v1/auth/workspace-login` | Login or PortalCredentials | 200 WorkspaceToken | Public |
| POST | `/api/v1/organizations/{org_id}/polls` | PollInput | 201 ID | Staff |
| GET | `/api/v1/organizations/{org_id}/polls` | – | 200 Poll[] | Staff |
| POST | `/api/v1/organizations/{org_id}/polls/{poll_id}/approve` | – | 200 OK | Staff |
| POST | `/api/v1/organizations/{org_id}/polls/{poll_id}/close` | – | 200 OK | Staff |
| GET | `/api/v1/voice/polls` | – | 200 ActivePoll[] | Staff |
| POST | `/api/v1/voice/polls/{poll_id}/ticket` | – | 201 AccessCode | Staff |
| POST | `/api/v1/voice/ballot` | Ballot | 200 OK | Public |
| GET | `/api/v1/organizations/{org_id}/polls/{poll_id}/results` | – | 200 PollResult[] | Staff |
| POST | `/api/v1/organizations/{org_id}/participants` | LearnerInput | 201 Learner | Staff |
| GET | `/api/v1/organizations/{org_id}/participation-polls` | – | 200 Poll[] | Staff |
| POST | `/api/v1/organizations/{org_id}/participation-links` | LinkInput | 201 Grant | Staff |
| POST | `/api/v1/participation/inspect` | Ticket | 200 ActivityInfo | Public |
| POST | `/api/v1/participation/submit` | Answer | 200 OK | Public |
| POST | `/api/v1/lessons` | Lesson | 201 ID | Staff |
| GET | `/api/v1/lessons/pending` | – | 200 Card[] | Staff |
| PUT | `/api/v1/lessons/{lesson_id}/approval` | approved | 200 OK | Staff |
| GET | `/api/v1/packs/{locale}` | audience, topic | 200 Card[] | Public |
| POST | `/api/v1/rights/search` | Search | 200 Card[] | Public |
| GET | `/api/v1/packs/{locale}/manifest` | audience, topic | 200 Manifest | Public |
| POST | `/api/v1/organizations/{org_id}/assessments` | Batch, Idempotency-Key | 201 Gap | Staff |
| GET | `/api/v1/organizations/{org_id}/assessments` | – | 200 Gap[] | Staff |
| POST | `/api/v1/sms/subscriptions` | Enrollment | 201 State | Staff |
| POST | `/api/v1/sms/subscriptions/{subscription_id}/commands` | Action | 200 State | Staff |
| POST | `/api/v1/sms/simulate` | – | 200 Preview | Staff |
| POST | `/api/v1/organizations/{org_id}/sync` | app__modules__sync__Upload | 200 Result | Staff |
| GET | `/api/v1/public/impact` | – | 200 Public | Public |
| GET | `/api/v1/organizations/{org_id}/impact/school` | – | 200 Overview | Staff |
| GET | `/api/v1/organizations/{org_id}/impact/partner` | – | 200 PartnerImpact | Staff |
| POST | `/api/v1/admin/impact/drafts` | – | 201 Draft | Staff |
| POST | `/api/v1/admin/impact/drafts/{draft_id}/publish` | – | 200 OK | Staff |
| POST | `/api/v1/admin/communities` | Community | 201 ID | Staff |
| PUT | `/api/v1/admin/schools/{school_id}/community` | CommunityLink | 200 OK | Staff |
| GET | `/api/v1/organizations/{org_id}/community` | – | 200 CommunityInfo or null | Staff |
| PUT | `/api/v1/admin/stakeholders/{partner_id}/organization` | StakeholderLink | 200 OK | Staff |
| DELETE | `/api/v1/admin/stakeholders/{partner_id}/organization` | – | 200 OK | Staff |
| GET | `/api/v1/partner/opportunities` | offset | 200 Opportunity[] | Staff |
| POST | `/api/v1/partner/opportunities/{need_id}/pledges` | Offer, Idempotency-Key | 201 ID | Staff |
| GET | `/api/v1/partner/commitments` | – | 200 Pledge[] | Staff |
| PUT | `/api/v1/schools/{school_id}/learners/{learner_id}/reach` | Evidence | 200 OK | Staff |
| DELETE | `/api/v1/schools/{school_id}/learners/{learner_id}/reach/{program}` | – | 200 OK | Staff |
| GET | `/api/v1/public/reach` | – | 200 ReachSnapshot | Public |
| POST | `/api/v1/admin/reach/drafts` | – | 201 ID | Staff |
| POST | `/api/v1/admin/reach/drafts/{draft_id}/publish` | – | 200 OK | Staff |
| DELETE | `/api/v1/admin/reach/drafts/{draft_id}` | – | 200 OK | Staff |
| PUT | `/api/v1/organizations/{org_id}/resource-demand/{kind}` | Demand | 200 OK | Staff |
| GET | `/api/v1/organizations/{org_id}/resource-demand/{kind}/evaluation` | horizon | 200 Experiment or Review | Staff |
| GET | `/api/v1/admin/audit` | limit, before | 200 Event[] | Staff |
| PUT | `/api/v1/admin/staff/{staff_id}/active` | active | 200 OK | Staff |
| GET | `/api/v1/admin/operations` | – | 200 Operations | Staff |
| POST | `/api/v1/messaging/contacts` | Consent | 201 Enrolled | Staff |
| GET | `/api/v1/messaging/contacts` | limit, offset | 200 Contact-Output[] | Staff |
| POST | `/api/v1/messaging/join-invitations` | – | 201 JoinInvitation | Staff |
| POST | `/api/v1/messaging/join` | GuardianJoin | 201 Enrolled | Public |
| DELETE | `/api/v1/messaging/join-invitations/{invite_id}` | – | 200 OK | Staff |
| PUT | `/api/v1/messaging/contacts/{contact_id}/renew` | Consent | 200 Enrolled | Staff |
| POST | `/api/v1/messaging/contacts/{contact_id}/review` | Decision | 200 Contact-Output | Staff |
| POST | `/api/v1/messaging/contacts/{contact_id}/pause` | – | 200 OK | Staff |
| POST | `/api/v1/messaging/opt-out` | Stop | 200 OK | Staff |
| POST | `/api/v1/messaging/withdraw` | Withdraw | 200 OK | Public |
| POST | `/api/v1/messaging/inbound/opt-out` | Stop, X-Gateway-Token | 200 OK | Public |
| POST | `/api/v1/messaging/templates` | Template | 201 ID | Staff |
| GET | `/api/v1/messaging/templates` | limit, offset | 200 TemplateInfo[] | Staff |
| PUT | `/api/v1/messaging/templates/{template_id}` | approved | 200 OK | Staff |
| GET | `/api/v1/messaging/deliveries` | limit, offset | 200 Delivery-Output[] | Staff |
| POST | `/api/v1/messaging/nextsms/callback` | Callback | 200 OK | Public |
| POST | `/api/v1/messaging/inbound/reply` | Reply, X-Gateway-Token | 200 ReplyResult | Public |
| POST | `/api/v1/admin/staff/invitations` | Invitation | 201 InviteInfo | Staff |
| POST | `/api/v1/admin/staff/{staff_id}/recovery` | – | 201 InviteInfo | Staff |
| DELETE | `/api/v1/admin/staff/invitations/{invite_id}` | – | 200 OK | Staff |
| POST | `/api/v1/auth/invitations/setup` | Claim | 200 Setup | Public |
| POST | `/api/v1/auth/invitations/confirm` | Confirm | 200 OK | Public |
| PUT | `/api/v1/organizations/{org_id}/notification-email` | Address | 200 MailStatus | Staff |
| GET | `/api/v1/organizations/{org_id}/notification-email` | – | 200 MailStatus | Staff |
| DELETE | `/api/v1/organizations/{org_id}/notification-email` | – | 200 OK | Staff |
| PUT | `/api/v1/admin/organizations/{org_id}/notification-email` | Address | 200 MailStatus | Staff |
| GET | `/api/v1/organizations/{org_id}/notifications` | limit, offset | 200 Notice[] | Staff |
| PUT | `/api/v1/organizations/{org_id}/notifications/{notice_id}/acknowledge` | – | 200 OK | Staff |
| POST | `/api/v1/admin/media` | app__modules__media__Upload | 201 Asset | Staff |
| GET | `/api/v1/admin/media` | limit, offset | 200 Asset[] | Staff |
| PUT | `/api/v1/admin/media/{asset_id}` | Approval | 200 OK | Staff |
| GET | `/media/{filename}` | Range | 200 string | Public |
| GET | `/api/v1/admin/media/{asset_id}/preview` | – | 200 string | Staff |
| PUT | `/api/v1/admin/schools/{school_id}/focal` | FocalAssignment | 200 OK | Staff |
| PUT | `/api/v1/admin/schools/{school_id}/event-partners` | PartnerAssignment | 200 OK | Staff |
| POST | `/api/v1/schools/{school_id}/learners` | LearnerInput | 201 LearnerEnrollment | Staff |
| GET | `/api/v1/schools/{school_id}/learners` | – | 200 Learner[] | Staff |
| PUT | `/api/v1/schools/{school_id}/learners/{learner_id}/consent` | ConsentUpdate | 200 OK | Staff |
| POST | `/api/v1/portal/login` | PortalCredentials | 200 Token | Public |
| GET | `/api/v1/portal/me` | – | 200 PortalPrincipal | Staff |
| POST | `/api/v1/portal/logout` | – | 200 OK | Staff |
| POST | `/api/v1/schools/{school_id}/learners/{learner_id}/reset` | – | 200 LearnerEnrollment | Staff |
| GET | `/api/v1/events/context` | – | 200 Context | Staff |
| GET | `/api/v1/events` | limit, offset | 200 AccessibleEvent[] | Staff |
| POST | `/api/v1/events` | EventCreate | 201 ID | Staff |
| GET | `/api/v1/events/my` | – | 200 MyRSVP[] | Staff |
| GET | `/api/v1/events/images` | – | 200 ID[] | Staff |
| GET | `/api/v1/events/notifications` | – | 200 EventNotice[] | Staff |
| PUT | `/api/v1/events/notifications/{notice_id}/read` | – | 200 OK | Staff |
| GET | `/api/v1/events/{event_id}` | – | 200 AccessibleEvent | Staff |
| PUT | `/api/v1/events/{event_id}` | EventInput | 200 OK | Staff |
| GET | `/api/v1/events/{event_id}/image` | – | 200 – | Staff |
| POST | `/api/v1/events/{event_id}/approve` | – | 200 OK | Staff |
| POST | `/api/v1/events/{event_id}/cancel` | – | 200 OK | Staff |
| PUT | `/api/v1/events/{event_id}/rsvp` | RSVPInput | 200 ID | Staff |
| GET | `/api/v1/events/{event_id}/roster` | – | 200 RosterRow[] | Staff |
| GET | `/api/v1/events/{event_id}/attendance.csv` | – | 200 – | Staff |
| PUT | `/api/v1/events/{event_id}/roster/{rsvp_id}/attendance` | AttendanceInput | 200 OK | Staff |
| GET | `/api/v1/menstrual/my` | – | 200 PadRequestView[] | Staff |
| POST | `/api/v1/menstrual/my` | PadRequestInput | 201 PadRequestView | Staff |
| POST | `/api/v1/menstrual/my/{request_id}/cancel` | – | 200 PadRequestView | Staff |
| POST | `/api/v1/schools/{school_id}/menstrual/requests` | TeacherPadRequest | 201 PadRequestView | Staff |
| GET | `/api/v1/schools/{school_id}/menstrual/requests` | limit, offset | 200 TeacherPadRequestView[] | Staff |
| GET | `/api/v1/schools/{school_id}/menstrual/stock` | – | 200 Balance | Staff |
| PUT | `/api/v1/schools/{school_id}/menstrual/requests/{request_id}` | PadDecision | 200 PadRequestView | Staff |
| GET | `/api/v1/schools/{school_id}/menstrual/monthly` | month | 200 MonthlyPadReport | Staff |
| PUT | `/api/v1/admin/schools/{school_id}/welfare` | WelfareAssignment | 200 OK | Staff |
| POST | `/api/v1/safety/report` | StudentCaseInput | 201 CaseReceipt | Staff |
| GET | `/api/v1/safety/my` | – | 200 CaseStatus[] | Staff |
| POST | `/api/v1/safety/receipt` | ReceiptLookup | 200 CaseStatus | Staff |
| POST | `/api/v1/schools/{school_id}/safety/cases` | TeacherCaseInput | 201 CaseReceipt | Staff |
| GET | `/api/v1/schools/{school_id}/safety/cases` | limit, offset | 200 CaseSummary[] | Staff |
| GET | `/api/v1/schools/{school_id}/safety/cases/{case_id}` | – | 200 CaseDetail | Staff |
| GET | `/api/v1/schools/{school_id}/safety/cases/{case_id}/audit` | – | 200 CaseLog[] | Staff |
| PUT | `/api/v1/schools/{school_id}/safety/cases/{case_id}/status` | CaseDecision | 200 CaseStatus | Staff |
| GET | `/api/v1/schools/{school_id}/early-years/{learner_id}/needs` | – | 200 EarlyNeeds | Staff |
| PUT | `/api/v1/schools/{school_id}/early-years/{learner_id}/needs` | EarlyNeeds | 200 OK | Staff |
| PUT | `/api/v1/schools/{school_id}/early-years/{learner_id}/attendance` | EarlyAttendance | 200 OK | Staff |
| GET | `/api/v1/schools/{school_id}/early-years/{learner_id}/attendance` | – | 200 EarlyAttendance[] | Staff |
| GET | `/api/v1/early-years/guardian/alerts` | – | 200 GuardianAlert[] | Staff |
| POST | `/api/v1/schools/{school_id}/early-years/{learner_id}/devices` | DeviceIssueInput | 201 ID | Staff |
| GET | `/api/v1/schools/{school_id}/early-years/{learner_id}/devices` | – | 200 DeviceIssue[] | Staff |
| PUT | `/api/v1/schools/{school_id}/early-years/{learner_id}/devices/{issue_id}/resolve` | – | 200 OK | Staff |
| GET | `/api/v1/early-years/guardian/voice` | – | 200 VoiceMessage[] | Staff |
| POST | `/api/v1/early-years/guardian/voice` | GuardianAudio | 201 ID | Staff |
| GET | `/api/v1/schools/{school_id}/early-years/voice` | – | 200 VoiceMessage[] | Staff |
| GET | `/api/v1/schools/{school_id}/early-years/voice/{message_id}/audio` | – | 200 – | Staff |
| GET | `/api/v1/admin/learning` | – | 200 AgeContent[] | Staff |
| POST | `/api/v1/admin/learning` | AgeContentInput | 201 ID | Staff |
| PUT | `/api/v1/admin/learning/{content_id}/approval` | approved | 200 OK | Staff |
| GET | `/api/v1/learning` | category | 200 AgeContent[] | Staff |
| POST | `/api/v1/learning/rights/search` | AgeSearch | 200 AgeContent[] | Staff |
| POST | `/api/v1/schools/{school_id}/learning/rights/search` | AgeSearch, age_band | 200 AgeContent[] | Staff |
| GET | `/api/v1/schools/{school_id}/learning` | age_band, category | 200 AgeContent[] | Staff |
| GET | `/api/v1/learning/{content_id}/media/{asset_id}` | school_id | 200 – | Staff |
