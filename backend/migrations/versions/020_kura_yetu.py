"""Private school priority polls with unlinkable-at-application-layer tallies."""

from alembic import op
from sqlalchemy import text

revision = "020"
down_revision = "019"


def upgrade():
    op.execute("""
    CREATE TABLE priority_poll (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), school uuid NOT NULL REFERENCES organization,
      creator uuid NOT NULL REFERENCES staff, reviewer uuid REFERENCES staff CHECK(creator<>reviewer),
      closes date NOT NULL, cancelled boolean NOT NULL DEFAULT false,
      options text[] NOT NULL CHECK(cardinality(options) BETWEEN 2 AND 5 AND
        options <@ ARRAY['water','supplies','access','privacy','learning']::text[]));
    CREATE TABLE poll_claim (
      poll uuid REFERENCES priority_poll, learner uuid REFERENCES learner_profile, PRIMARY KEY(poll,learner));
    CREATE TABLE poll_ticket (
      digest text PRIMARY KEY, poll uuid NOT NULL REFERENCES priority_poll, expires timestamptz NOT NULL);
    CREATE TABLE poll_tally (
      poll uuid REFERENCES priority_poll, category text NOT NULL,
      votes integer NOT NULL DEFAULT 0 CHECK(votes>=0), PRIMARY KEY(poll,category));
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute("""
        GRANT SELECT,INSERT,UPDATE ON priority_poll,poll_tally TO sauti_runtime;
        GRANT SELECT,INSERT,DELETE ON poll_claim TO sauti_runtime;
        GRANT SELECT,INSERT,DELETE ON poll_ticket TO sauti_runtime;
        """)


def downgrade():
    op.execute("DROP TABLE poll_tally,poll_ticket,poll_claim,priority_poll")
