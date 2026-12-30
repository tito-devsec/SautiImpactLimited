"""Staff accounts and opaque sessions."""

from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.execute("""
    CREATE TABLE staff (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), username text UNIQUE NOT NULL,
      password_hash text NOT NULL, otp_secret bytea NOT NULL, last_step bigint NOT NULL DEFAULT -1,
      admin boolean NOT NULL DEFAULT false, active boolean NOT NULL DEFAULT true);
    CREATE TABLE login_attempt(
      subject text PRIMARY KEY, window_start timestamptz NOT NULL DEFAULT now(), attempts int NOT NULL);
    CREATE TABLE staff_session(
      digest text PRIMARY KEY, staff_id uuid NOT NULL REFERENCES staff,
      expires timestamptz NOT NULL);
    CREATE INDEX session_owner ON staff_session(staff_id);
    CREATE TABLE audit (
      id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, actor uuid REFERENCES staff,
      event text NOT NULL, object_id uuid, happened_at timestamptz NOT NULL DEFAULT now());
    """)


def downgrade():
    op.execute("DROP TABLE audit,staff_session,login_attempt,staff")
