"""Private child protection case workflow with independent school-scoped welfare role."""

from alembic import op
from sqlalchemy import text

revision = "016"
down_revision = "015"


def upgrade():
    op.execute("""
    CREATE TABLE school_welfare (
      school uuid PRIMARY KEY REFERENCES organization, staff_id uuid NOT NULL REFERENCES staff,
      verified_by uuid NOT NULL REFERENCES staff CHECK(verified_by<>staff_id), verified_at timestamptz NOT NULL DEFAULT now());
    CREATE TABLE safeguarding_case (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), school uuid NOT NULL REFERENCES organization,
      learner_id uuid REFERENCES learner_profile, created_by uuid REFERENCES staff,
      source text NOT NULL CHECK(source IN ('student','teacher')),
      anonymous boolean NOT NULL, receipt_digest text NOT NULL UNIQUE,
      category text NOT NULL CHECK(category IN ('bullying','touching','violence','child_marriage_risk','other')),
      urgent boolean NOT NULL, detail_cipher bytea NOT NULL,
      status text NOT NULL DEFAULT 'submitted' CHECK(status IN ('submitted','acknowledged','in_review','referred','resolved')),
      created timestamptz NOT NULL DEFAULT now(), updated timestamptz NOT NULL DEFAULT now(),
      CHECK(anonymous=(learner_id IS NULL)), CHECK((source='teacher')=(created_by IS NOT NULL)),
      CHECK(source<>'teacher' OR NOT anonymous));
    CREATE INDEX cases_school ON safeguarding_case(school,urgent DESC,created);
    CREATE TABLE safeguarding_case_log (
      id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, case_id uuid NOT NULL REFERENCES safeguarding_case,
      actor uuid REFERENCES staff, action text NOT NULL, status text NOT NULL, happened_at timestamptz NOT NULL DEFAULT now());
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute("""
        GRANT SELECT,INSERT,UPDATE ON school_welfare,safeguarding_case TO sauti_runtime;
        GRANT SELECT,INSERT ON safeguarding_case_log TO sauti_runtime;
        GRANT USAGE ON SEQUENCE safeguarding_case_log_id_seq TO sauti_runtime;
        """)


def downgrade():
    op.execute("DROP TABLE safeguarding_case_log,safeguarding_case,school_welfare")
