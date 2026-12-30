"""Private, consented pad requests and atomic stock ledger fulfillment."""

from alembic import op
from sqlalchemy import text

revision = "015"
down_revision = "014"


def upgrade():
    op.execute("""
    CREATE TABLE pad_request (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), school uuid NOT NULL REFERENCES organization,
      learner_id uuid NOT NULL REFERENCES learner_profile, requested_by uuid REFERENCES staff,
      units integer NOT NULL CHECK(units BETWEEN 1 AND 30),
      status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','fulfilled','declined','cancelled')),
      created timestamptz NOT NULL DEFAULT now(), updated timestamptz NOT NULL DEFAULT now(),
      fulfilled_at timestamptz, movement_id uuid UNIQUE REFERENCES movement(id),
      CHECK((status='fulfilled')=(movement_id IS NOT NULL AND fulfilled_at IS NOT NULL)));
    CREATE UNIQUE INDEX pad_request_open ON pad_request(learner_id) WHERE status IN ('pending','approved');
    CREATE INDEX pad_request_school ON pad_request(school,created DESC);
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute("GRANT SELECT,INSERT,UPDATE ON pad_request TO sauti_runtime")


def downgrade():
    op.execute("DROP TABLE pad_request")
