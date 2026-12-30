# Security assessment and regression gates

The automated assessment covers the OWASP API Security Top 10 (2023). It is a scoped developer-led assessment against synthetic data, not a certification or independent penetration test.

| Risk | Implemented controls and verification |
|---|---|
| API1 object-level authorization | Membership-derived tenant scope; explicit invitation checks; cross-org notice denial; existing inventory/pledge tests and restricted PostgreSQL row policies. |
| API2 authentication | Argon2, MFA replay prevention, short opaque tokens, revocation, throttles and separate setup codes. Test login, recovery and expired/revoked sessions. |
| API3 property-level authorization | Strict request models; response projections remove phones, proofs and mail addresses; no arbitrary status or payload fields. |
| API4 resource consumption | Bounded JSON/media sizes, pagination on new lists, atomic shared PostgreSQL budgets, worker daily limits and bounded local load test. A public-facing edge rate/connection limit remains deployment-specific. |
| API5 function authorization | Staff, head, coordinator, safeguarding and distinct-admin approval roles; unauthenticated contract and role tests. |
| API6 sensitive flows | Idempotent stock/pledge transactions, single-use invitations, verified contacts, one message/day, explicit opt-out, independent review and delivery reconciliation. |
| API7 SSRF | No fetching arbitrary lesson or media URLs; fixed carrier host, HTTPS, redirects disabled; optional model loaded from verified local directory. SMTP host is deployment-controlled. |
| API8 configuration | Non-owner DB user, no-store, content-type protections, production docs disabled, read-only/capability-dropped app containers, TLS reverse proxy template and mounted secrets. |
| API9 inventory | Generated OpenAPI and TypeScript, contract equality check, named service routes, production docs disabled; release review needed for deprecations. |
| API10 third-party consumption | Bounded outbound timeouts, TLS, provider response validation, exact provider IDs and callback authentication, unknown outcomes and no blind resend. |

## Automated gates

- Ruff and PostgreSQL migration up/down/up and integration tests. Integration includes multiple concurrent clients and role isolation. Synthetic-only.
- Bandit SAST (medium+ severity and confidence); review lower-confidence warnings manually. Static SQL strings and explicit parameter binding remain required.
- pip-audit strict against pinned default Python runtime dependencies. Dependency versions are locked but not a platform-specific hash lock; optional semantic stack needs its own audit.
- npm audit and locked compiler/IndexedDB test dependencies.
- Grype via commit-pinned Anchore Action scans the built image. Fixable high/critical findings block the job; all high/critical findings are separately reported. Scanner availability and database freshness must be checked.
- HTTP-level DAST script only allows loopback, tests authorization, response privacy, malformed input, rate/body boundaries and disabled docs. This is a targeted regression suite rather than a full external web crawler.
- Bounded load smoke uses health, readiness and public impact, no real records or paid messaging. An extended authenticated load test on staging is separate.
- Encrypted backup/restore drill and scheduler heartbeat. GPG requires an agent and the CI runner must support it.
- Frontend WebCrypto signature integrity and IndexedDB scope/acknowledgement test. Service worker only caches static shell; authenticated synchronization requires an active signed-in client.

Follow the deployment checklist in operations.md and the [OWASP API Security Top 10](https://owasp.org/API-Security/). A green scan is evidence of the specific test scope and database at the time of execution, not proof that the service is immune to vulnerabilities.

Repository owner controls (branch rules, secret push protection, vulnerability alerts, code scanning and access management) must be verified in GitHub Settings, as documented in repository-security.md.
