"""Short-lived adult verification, approved identity bindings and request receipts."""

from alembic import op
from sqlalchemy import text

revision = "023"
down_revision = "022"


def upgrade():
    op.execute("""
    ALTER TABLE public_request ADD COLUMN read_at timestamptz;
    CREATE TABLE adult_challenge(
        digest text PRIMARY KEY, channel text NOT NULL, payload bytea NOT NULL,
        expires timestamptz NOT NULL DEFAULT now()+interval '5 minutes'
    );
    CREATE INDEX challenge_expiry ON adult_challenge(expires);
    CREATE TABLE adult_binding(
        subject text PRIMARY KEY, application uuid UNIQUE REFERENCES public_request ON DELETE SET NULL,
        account uuid UNIQUE REFERENCES staff ON DELETE CASCADE
    );
    CREATE TABLE verification_budget(
        channel text NOT NULL, day date NOT NULL, used integer NOT NULL,
        PRIMARY KEY(channel,day)
    );
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute(
            "GRANT SELECT,INSERT,UPDATE,DELETE ON adult_challenge,adult_binding,verification_budget TO sauti_runtime"
        )


def downgrade():
    op.execute(
        "DROP TABLE adult_challenge,adult_binding,verification_budget; ALTER TABLE public_request DROP COLUMN read_at"
    )
