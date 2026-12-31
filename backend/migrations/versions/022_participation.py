"""Short-lived grants for a single school activity."""

from alembic import op
from sqlalchemy import text

revision = "022"
down_revision = "021"


def upgrade():
    op.execute("""
    CREATE TABLE participation_link(
      digest text PRIMARY KEY,
      learner uuid NOT NULL REFERENCES learner_profile ON DELETE CASCADE,
      issuer uuid NOT NULL REFERENCES staff ON DELETE CASCADE,
      activity text NOT NULL CHECK(activity IN ('feedback','vote','pads')),
      poll uuid REFERENCES priority_poll ON DELETE CASCADE,
      expires timestamptz NOT NULL DEFAULT (now()+interval '15 minutes'),
      CHECK ((activity='vote')=(poll IS NOT NULL)),
      UNIQUE(learner,activity)
    );
    CREATE INDEX participation_expiry ON participation_link(expires);
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute("GRANT SELECT,INSERT,DELETE ON participation_link TO sauti_runtime")


def downgrade():
    op.execute("DROP TABLE participation_link")
