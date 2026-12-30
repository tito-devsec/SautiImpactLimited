# Backend development

Use Python 3.12, PostgreSQL 16 and a recent Docker Compose installation. Run all commands here from the backend directory. Do not reuse test credentials or enter learner information.

## Local stack

Generate independent local passwords and a Fernet key. The script creates a new file exclusively. Keep the key for the lifetime of the database. Losing it makes existing staff authenticator secrets unreadable.

```bash
python - <<'PY'
import base64, os, secrets
with open(os.open(".env",os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"w") as f:
    print("POSTGRES_PASSWORD="+secrets.token_hex(24),file=f)
    print("RUNTIME_PASSWORD="+secrets.token_hex(24),file=f)
    print("ENCRYPTION_KEY="+base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),file=f)
PY
docker compose up -d --build
docker compose ps -a
curl --fail http://127.0.0.1:8000/ready
```

On a new volume the database initializes a non-owner runtime login, then migrate applies Alembic revisions and exits. The API starts after a successful migration. The database has no published port. Use `docker compose down` to stop without deleting the data. Changing .env does not rotate existing database credentials. Never use a shared test database for development.

## Staff access

Create an administrator, a school head and a matron from a private terminal. Each command prompts for a password and confirms the authenticator code. Do not record this session. Use separate operators for approval. Share only the returned staff UUID with the administrator. Wait for a new authenticator code before logging in.

```bash
docker compose run --rm migrate python -m app.provision operator --admin
docker compose run --rm migrate python -m app.provision school.head
docker compose run --rm migrate python -m app.provision school.matron
```

Use POST /api/v1/auth/login, then Authorize in [Swagger UI](http://127.0.0.1:8000/docs). The [integration guide](../document/api.md) covers subsequent calls. There is no default password, public staff registration or outbound email.

## Native development and CI

Use a disposable PostgreSQL cluster dedicated to tests. The owner must be able to create roles. Set DATABASE_URL to its SQLAlchemy psycopg URL with a database name ending in _test. Tests write synthetic rows and prepare roles. Start from a fresh test database each run. Never run downgrade base on a database containing data you need.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install '.[dev]'
export DATABASE_URL=postgresql+psycopg://localhost/sauti_test
python -m tests.prepare_database
python -m alembic upgrade head
python -m alembic downgrade base
python -m alembic upgrade head
ruff check app tests migrations
ruff format --check app tests migrations
python -m pytest -q
```

For native serving use a separate migrated development database, a non-owner runtime role, and ENCRYPTION_KEY, then run `python -m uvicorn app.main:app --no-access-log`. Keep docs local. Alembic uses a separate privileged process. See ops/init-db.sh for database provisioning before the first migration. On a new release review every migration and add explicit runtime grants for new tables.

## Changing the contract

Run `python -m app.contract` here and regenerate the TypeScript declarations from [frontend](../frontend/README.md). Commit the schema and tests together. CI compares the checked-in schema to the running app.

## Messaging, maintenance and offline packages

The [NEXT-SMS integration guide](../document/messaging.md) covers credentials, sandbox, consent, delivery and opt-out. Messages are disabled by default. Generate a separate SMS encryption key and HMAC suppression key before enrolling recipients.

Run app.maintenance daily as the restricted runtime identity via a trusted scheduler (docker compose exec api python -m app.maintenance). It removes expired sessions, passes, aged invitations, resolved suggestions older than 90 days and aged expired SMS ciphertext. Unresolved suggestions require human follow-up; suppression hashes remain. Confirm actual retention policy with the controller.

For offline signatures, provision a base64-encoded raw Ed25519 32-byte private key via SIGNING_KEY and independently distribute the matching public key to the frontend. Optional semantic retrieval uses the semantic dependency group and a vetted local multilingual E5 model snapshot via RIGHTS_MODEL_PATH. Calibrate RIGHTS_SIMILARITY_THRESHOLD on reviewed Kiswahili queries before enabling. No automatic model downloads or generative answers.

## Finalization and production

See [operations](../document/operations.md) and [security assessment](../document/security-assessment.md). Default runtime dependencies are transitive-version locked in requirements.lock. Local development Compose starts the notification/maintenance scheduler with outbound email disabled by default. The production template mounts external secrets, uses Caddy TLS and separate network roles. Do not deploy to an unowned domain or enable live providers before approval.
