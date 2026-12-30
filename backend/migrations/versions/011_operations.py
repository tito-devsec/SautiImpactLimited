"""Institutional controls, inventory corrections and staff onboarding."""

from alembic import op
from sqlalchemy import text

revision = "011"
down_revision = "010"


def upgrade():
    op.execute("""
    ALTER TABLE movement DROP CONSTRAINT movement_kind_check;
    ALTER TABLE movement ADD CONSTRAINT movement_kind_check CHECK(kind IN ('opening','issue','loss','receipt','adjust_in','adjust_out'));
    CREATE TABLE adjustment (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org uuid NOT NULL REFERENCES organization,
      creator uuid NOT NULL REFERENCES staff, reviewer uuid REFERENCES staff CHECK(reviewer<>creator),
      kind text NOT NULL CHECK(kind IN ('adjust_in','adjust_out')), units int NOT NULL CHECK(units>0),
      reason text NOT NULL CHECK(reason IN ('count_error','damaged','reconciliation')),
      state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','approved','rejected')),
      movement uuid REFERENCES movement, CHECK((state='approved')=(movement IS NOT NULL)));
    CREATE TABLE service_calendar(org uuid REFERENCES organization, day date, open boolean NOT NULL, PRIMARY KEY(org,day));
    ALTER TABLE need ADD COLUMN cancelled boolean NOT NULL DEFAULT false;
    ALTER TABLE pledge ADD COLUMN cancelled boolean NOT NULL DEFAULT false;
    ALTER TABLE pledge ADD COLUMN cleared_by uuid REFERENCES staff;
    CREATE TABLE staff_invite (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), secret text UNIQUE NOT NULL, username text NOT NULL,
      creator uuid NOT NULL REFERENCES staff, expires timestamptz NOT NULL,
      target uuid REFERENCES staff, claimed timestamptz,
      password_hash text, otp_secret bytea);
    CREATE UNIQUE INDEX active_invite_username ON staff_invite(username) WHERE claimed IS NULL;
    """)
    for table in ("adjustment", "service_calendar"):
        op.execute(f"""ALTER TABLE {table} ENABLE ROW LEVEL SECURITY; ALTER TABLE {table} FORCE ROW LEVEL SECURITY;
        CREATE POLICY tenant ON {table} USING (org=nullif(current_setting('app.org',true),'')::uuid)
        WITH CHECK(org=nullif(current_setting('app.org',true),'')::uuid)""")
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute("""GRANT SELECT,INSERT,UPDATE ON adjustment,service_calendar,staff_invite TO sauti_runtime;
        GRANT DELETE ON staff_invite TO sauti_runtime;
        GRANT INSERT(username,password_hash,otp_secret) ON staff TO sauti_runtime;
        GRANT UPDATE(password_hash,otp_secret) ON staff TO sauti_runtime;""")


def downgrade():
    # Rollback is deliberately blocked if corrections exist; never erase ledger history.
    op.execute("""DROP TABLE staff_invite,service_calendar,adjustment;
    ALTER TABLE pledge DROP COLUMN cleared_by,DROP COLUMN cancelled;
    ALTER TABLE need DROP COLUMN cancelled;
    ALTER TABLE movement DROP CONSTRAINT movement_kind_check;
    ALTER TABLE movement ADD CONSTRAINT movement_kind_check CHECK(kind IN ('opening','issue','loss','receipt'));""")
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute(
            """REVOKE INSERT(username,password_hash,otp_secret), UPDATE(password_hash,otp_secret) ON staff FROM sauti_runtime"""
        )
