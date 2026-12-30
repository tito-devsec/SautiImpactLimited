"""Teacher-led early years, guardian alerts and private voice messages."""

from alembic import op
from sqlalchemy import text

revision = "017"
down_revision = "016"


def upgrade():
    op.execute("""
    CREATE TABLE early_needs (
      learner_id uuid PRIMARY KEY REFERENCES learner_profile, school uuid NOT NULL REFERENCES organization,
      hearing text NOT NULL CHECK(hearing IN ('unknown','support_needed','no_current_need')),
      vision text NOT NULL CHECK(vision IN ('unknown','support_needed','no_current_need')),
      mobility text NOT NULL CHECK(mobility IN ('unknown','support_needed','no_current_need')),
      learning text NOT NULL CHECK(learning IN ('unknown','support_needed','no_current_need')),
      updated timestamptz NOT NULL DEFAULT now(), recorded_by uuid NOT NULL REFERENCES staff);
    CREATE TABLE early_attendance (
      learner_id uuid NOT NULL REFERENCES learner_profile, school uuid NOT NULL REFERENCES organization,
      day date NOT NULL, status text NOT NULL CHECK(status IN ('present','absent')),
      recorded_by uuid NOT NULL REFERENCES staff, updated timestamptz NOT NULL DEFAULT now(), PRIMARY KEY(learner_id,day));
    CREATE TABLE early_device_issue (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), learner_id uuid NOT NULL REFERENCES learner_profile,
      school uuid NOT NULL REFERENCES organization, device text NOT NULL CHECK(device IN ('hearing','vision','mobility','communication','other')),
      problem text NOT NULL CHECK(problem IN ('broken','missing')), resolved boolean NOT NULL DEFAULT false,
      created timestamptz NOT NULL DEFAULT now(), recorded_by uuid NOT NULL REFERENCES staff);
    CREATE TABLE guardian_voice (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), learner_id uuid NOT NULL REFERENCES learner_profile,
      school uuid NOT NULL REFERENCES organization, mime text NOT NULL, audio_cipher bytea NOT NULL,
      size integer NOT NULL CHECK(size BETWEEN 1 AND 500000), created timestamptz NOT NULL DEFAULT now(), read_at timestamptz);
    CREATE INDEX guardian_voice_school ON guardian_voice(school,created DESC);
    CREATE TABLE age_content (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), age_band text NOT NULL CHECK(age_band IN ('6-9','10-12','13-19')),
      category text NOT NULL CHECK(category IN ('my_body','say_no','education','inclusion','safety','menstrual')),
      title_en text NOT NULL,title_sw text NOT NULL,body_en text NOT NULL,body_sw text NOT NULL,
      source text NOT NULL,reference text NOT NULL,valid_until date NOT NULL,
      audio_en uuid REFERENCES media_asset,audio_sw uuid REFERENCES media_asset,sign_video uuid REFERENCES media_asset,
      author uuid NOT NULL REFERENCES staff,reviewer uuid REFERENCES staff CHECK(reviewer<>author),
      CHECK(age_band<>'6-9' OR category<>'menstrual'));
    CREATE INDEX age_content_band ON age_content(age_band,category);
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute("""
        GRANT SELECT,INSERT,UPDATE ON early_needs,early_attendance,early_device_issue,age_content,guardian_voice TO sauti_runtime;
        GRANT DELETE ON guardian_voice TO sauti_runtime;
        """)


def downgrade():
    op.execute(
        "DROP TABLE age_content,guardian_voice,early_device_issue,early_attendance,early_needs"
    )
