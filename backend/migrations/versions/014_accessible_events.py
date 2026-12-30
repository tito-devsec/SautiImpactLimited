"""School-consented learner access, verified focal teachers and accessible events."""

from alembic import op
from sqlalchemy import text

revision = "014"
down_revision = "013"


def upgrade():
    op.execute("""
    CREATE TABLE school_focal (
      school uuid PRIMARY KEY REFERENCES organization,
      staff_id uuid NOT NULL REFERENCES staff,
      verified_by uuid NOT NULL REFERENCES staff CHECK(staff_id<>verified_by),
      verified_at timestamptz NOT NULL DEFAULT now());
    CREATE TABLE school_event_partner (
      school uuid NOT NULL REFERENCES organization, ngo uuid NOT NULL REFERENCES organization,
      approved_by uuid NOT NULL REFERENCES staff, PRIMARY KEY(school,ngo));
    CREATE TABLE learner_profile (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), school uuid NOT NULL REFERENCES organization,
      code text UNIQUE NOT NULL, age_band text NOT NULL CHECK(age_band IN ('6-9','10-12','13-19')),
      consent_basis text NOT NULL CHECK(consent_basis IN ('parent','school')),
      consent_at timestamptz NOT NULL DEFAULT now(), consent_until date NOT NULL,
      created_by uuid NOT NULL REFERENCES staff, active boolean NOT NULL DEFAULT true,
      CHECK((age_band='6-9')=(consent_basis='parent')));
    CREATE INDEX learner_school ON learner_profile(school);
    CREATE TABLE portal_account (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), learner_id uuid NOT NULL REFERENCES learner_profile,
      role text NOT NULL CHECK(role IN ('student','guardian')), username text UNIQUE NOT NULL,
      password_hash text NOT NULL, active boolean NOT NULL DEFAULT true, UNIQUE(learner_id,role));
    CREATE TABLE portal_session (
      digest text PRIMARY KEY, account_id uuid NOT NULL REFERENCES portal_account,
      expires timestamptz NOT NULL);
    CREATE INDEX portal_session_owner ON portal_session(account_id);
    CREATE TABLE accessible_event (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), school uuid NOT NULL REFERENCES organization,
      organizer uuid REFERENCES organization, creator uuid NOT NULL REFERENCES staff,
      title_en text NOT NULL, title_sw text NOT NULL, description_en text NOT NULL, description_sw text NOT NULL,
      starts_at timestamptz NOT NULL, location text NOT NULL,
      category text NOT NULL CHECK(category IN ('visit','training','club','sports','health')),
      features text[] NOT NULL CHECK(features <@ ARRAY['sign_language_interpreter','wheelchair_accessible','braille_materials','audio_description','accessible_toilet','transport']::text[]),
      capacity integer NOT NULL CHECK(capacity BETWEEN 1 AND 2000),
      image_id uuid REFERENCES media_asset,
      status text NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','approved','cancelled')),
      reviewer uuid REFERENCES staff CHECK(reviewer<>creator),
      revision integer NOT NULL DEFAULT 1 CHECK(revision>0),
      created timestamptz NOT NULL DEFAULT now(),
      CHECK(status<>'approved' OR reviewer IS NOT NULL));
    CREATE INDEX event_school ON accessible_event(school,starts_at);
    CREATE TABLE event_rsvp (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), event_id uuid NOT NULL REFERENCES accessible_event,
      learner_id uuid NOT NULL REFERENCES learner_profile, support_cipher bytea NOT NULL, support_erased boolean NOT NULL DEFAULT false,
      status text NOT NULL CHECK(status IN ('going','cancelled')),
      attendance text NOT NULL DEFAULT 'unmarked' CHECK(attendance IN ('unmarked','present','absent')),
      updated_at timestamptz NOT NULL DEFAULT now(), UNIQUE(event_id,learner_id));
    CREATE TABLE portal_notice (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), account_id uuid REFERENCES portal_account, staff_id uuid REFERENCES staff,
      kind text NOT NULL CHECK(kind IN ('event_pending','event_approved','event_updated','event_cancelled')),
      event_id uuid NOT NULL REFERENCES accessible_event, revision integer NOT NULL,
      title_en text NOT NULL, title_sw text NOT NULL, body_en text NOT NULL, body_sw text NOT NULL,
      created timestamptz NOT NULL DEFAULT now(), read_at timestamptz,
      delivery_channel text NOT NULL DEFAULT 'in_app' CHECK(delivery_channel='in_app'),
      CHECK((account_id IS NULL)<>(staff_id IS NULL)),
      UNIQUE(account_id,kind,event_id,revision), UNIQUE(staff_id,kind,event_id,revision));
    CREATE INDEX portal_notice_recipient ON portal_notice(account_id,created DESC);
    CREATE INDEX staff_notice_recipient ON portal_notice(staff_id,created DESC);
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute("""
        GRANT SELECT,INSERT,UPDATE,DELETE ON school_focal,school_event_partner,portal_session TO sauti_runtime;
        GRANT SELECT,INSERT,UPDATE ON learner_profile,portal_account,accessible_event,event_rsvp,portal_notice TO sauti_runtime;
        GRANT DELETE ON portal_notice TO sauti_runtime;
        """)


def downgrade():
    op.execute(
        "DROP TABLE portal_notice,event_rsvp,accessible_event,portal_session,portal_account,learner_profile,school_event_partner,school_focal"
    )
