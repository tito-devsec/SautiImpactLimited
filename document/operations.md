# Operations, staging and production

## Deployment boundary

The Compose configuration is a deployable template, not a running service. Use a disposable synthetic-data staging host/project first, then a separate production host, domain, database volume, encryption keys, carrier and SMTP controls. Do not share the staging and production core network subnet on one host without deliberately changing the proxy IP and Uvicorn trusted peer together. No real child information belongs in staging.

Use backend/compose.production.yaml and backend/ops/deployment.env.example. Caddy provisions HTTPS for a domain that the operator owns and points at the server. The API and PostgreSQL are not published on the host. The API has no external network connection; only the workers have outbound access. Uvicorn trusts forwarding headers only from the configured Caddy address. Configure upstream host firewall, egress rules, storage encryption, OS updates and resource budgets. Caddy accepts at most 7 MB, while the API permits 128 KiB except authenticated media uploads. Production disables documentation routes.

See [production domains](domains.md) for all DNS records, API hosts and redirects. Set SAUTI_DOMAIN to the staging hostname when copying the example for staging. The optional [identity and code delivery overrides](dashboard-access.md#verify-an-adult-identity) also enable API egress.

### Secrets

Provide actual secrets outside the repository in SECRET_DIR (or mount that material using a managed secrets service). Files have these exact names:

| File | Value |
|---|---|
| postgres_password, runtime_password | Separate random database passwords; use URL-safe passwords. |
| migration_url, runtime_url | SQLAlchemy postgres URLs to db/sauti; migration user postgres and restricted user sauti_runtime. |
| encryption_key, sms_encryption_key | Independent Fernet keys. |
| previous_encryption_keys, previous_sms_encryption_keys | Empty files initially; comma-separated old keys only during controlled rotation. |
| sms_phone_key, rate_limit_key | Independent stable, high-entropy random keys, at least 32 characters each. |
| signing_key | Base64 raw 32-byte Ed25519 private key. Independently deploy the matching public key in public/offline-config.js. |
| nextsms_callback_token, sms_inbound_token | Independent high-entropy gateway secrets. |
| nextsms_api_token, smtp_password | Empty files for disabled providers; actual credentials only when approved. |

Compose file-backed secret permissions must allow only the intended container identity plus the authorized host operator (API UID 10001, PostgreSQL's own UID for its files). Do not chmod the whole directory world-readable; configure explicit ownership/ACL and verify secret mounts on staging. Keep keys in a separate protected backup location. Do not paste them into chat, terminal history, GitHub or build arguments.

From backend, use an environment-specific project name and file:

    docker compose --env-file /protected/staging.env -p sauti-staging -f compose.production.yaml config --quiet
    docker compose --env-file /protected/staging.env -p sauti-staging -f compose.production.yaml up -d --build

Configure the equivalent COMPOSE_FILE, COMPOSE_PROJECT_NAME and environment before using the ops scripts. The API, scheduler and optional SMS worker expose health checks. Keep email/SMS disabled until explicit provider validation. The provider-check command runs ONLY the documented test endpoint with an operator-owned number; it never calls live delivery.

### Notifications and media

The scheduler generates institution inbox events for invited approved needs, pledge additions, due/overdue deliveries, visits, cancellations and completed pledges. Its DB lock and unique event keys prevent duplicate events across replicas. School heads and NGO coordinators see only their own organization's inbox. Email is generic operational text without personal details, tokens or school name. An operator proposes a verified institutional email and independent administrator confirms the exact address. Test mode marks a synthetic send without contacting SMTP; live mode uses certificate-validated SMTP SSL. Uncertain sends are not automatically repeated. There is no email of staff invitation secrets.

Media upload uses JSON base64 with a 5 MB decoded cap. Approved formats are MP3/Ogg, MP4/WebM, PNG/WebP, plain transcripts and WebVTT. The server validates bounded encoding and file signatures, stores immutable bytes and SHA-256, and requires independent rights/safeguarding/format review. Inspect the protected download and scan/transcode original files in a controlled environment before approving; magic bytes are not a malware detector or professional content verification. Only an approved asset referenced by currently approved, unexpired lesson content is public. A withdrawn asset is removed from new packs. No actual Tanzanian Sign Language recording or approved Kiswahili lesson is bundled; use licensed, professionally reviewed recordings, never identifiable learners. The media cap is suitable for short clips; operationally plan accessible renditions and storage capacity.

### Forecasting and semantic model

GET /inventory/forecast/evaluation fits a separate lagged Ridge candidate after 56 contiguous complete service days. It tests the last 14 one-step forecasts against the weighted baseline and gives a bounded 1–14 service-day experimental recursive projection. Never auto-promote from this evaluation; actual field accuracy and multi-step evaluation need real aggregate data. No individualized menstrual prediction.

The optional semantic runtime is built with SEMANTIC=true and audited separately when its dependencies/model are selected. Supply a pre-vetted flattened read-only multilingual E5 safetensors snapshot and the exact digest computed by app.retrieval.snapshot_digest. No network download, symlink, pickle or executable model artifact. app.rights_eval evaluates recall@3 and abstention on vetted synthetic/approved question-label data; retain a holdout and obtain local legal review. It neither publishes nor trains a generative model. Without an approved snapshot, the lexical retrieval remains usable.

### Rotation and retention

Run the scheduler continuously. It persists last successful generation and daily retention, prunes short-lived request budgets and marks stale/uncertain email attempts. Admin operations show scheduler and SMS heartbeats and uncertain counts. Configure an external monitoring system to execute backend/ops/check-deployment.sh and alert the on-call operator on nonzero status; test the alert delivery. The script checks TLS readiness, worker freshness and recent backups; it is not an installed monitoring service.

For key rotation, first take a verified backup and stop all writes/workers. Load the new primary key and retain the old in the previous-key file. On a restricted runtime connection execute:

    python -m app.rotate_keys --confirm-maintenance
    python -m app.rotate_keys --confirm-maintenance --verify-only

The transaction rewraps TOTP, invitation, institutional email and SMS ciphertext, preserving timestamps. Remove old keys only after readback, successful restore test and backup-key inventory. Keep old keys for compatible historical backups. The suppression HMAC key is purposefully stable: suppressed numbers lack plaintext, so never replace this key independently without a separately reviewed migration strategy. Rotate callback, SMTP and carrier keys at the providers. Rotate signing keys only with a reviewed public-key rollout that invalidates old offline packs.

### Backups and restoration

Install GnuPG on a trusted operations machine. Pin the verified encryption recipient fingerprint (public key), schedule daily backups using ops/backup.sh through a private system timer, and copy encrypted backups to protected off-host storage. The script streams pg_dump through GPG and emits a SHA-256 checksum. The decryption private key must never reside on the backup worker; keep it separately with recovery custodians. Enforce retention, immutable/versioned remote backups and access logs. A checksum alone is not a substitute for authenticated encryption/controlled storage.

Run ops/restore-drill.sh only on a separate isolated stack with the restoration key and a new sauti_restore_ database. It verifies the stored checksum and restores the custom archive transactionally. Verify schema revision, expected aggregate counts, tenant access constraints, current withdrawal state and key compatibility before ever considering promotion. Never restore over a live database. A restored snapshot may reintroduce withdrawn contacts; keep external messages disabled until reconciled. Record recovery time and recovery point. CI exercises encryption/decryption and disposable restoration. Production restoration and offsite retrieval still need an owner-led drill.

### Release checklist

- Verify all GitHub checks, scanner databases, SBOM and open findings. The image gate rejects fixable high/critical vulnerabilities and separately reports all high/critical findings, including unfixed ones. Review them before deployment. The source/locked runtime dependency checks are distinct from optional semantic dependencies and base OS scanning.
- Test domain/TLS, firewall, ingress limits, authenticated callback behavior, worker status, offsite backups and alerting.
- Configure real accounts and conduct explicit consenting-adult carrier and SMTP tests. Do not turn on live delivery simply because code is merged.
- Obtain agreed safeguarding and retention procedures, reviewed local content and pilot partner approval. Perform independent human security assessment and model validation before production use with children.
