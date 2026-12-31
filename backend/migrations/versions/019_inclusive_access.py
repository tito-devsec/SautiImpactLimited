"""Institutional resource needs, stakeholder scope and reviewed reach."""

from alembic import op
from sqlalchemy import text

revision = "019"
down_revision = "018"


def upgrade():
    op.execute("""
    CREATE TABLE community (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      name text NOT NULL, district text NOT NULL, region text NOT NULL,
      UNIQUE(name,district,region));
    CREATE TABLE school_community (
      school uuid PRIMARY KEY REFERENCES organization, community_id uuid NOT NULL REFERENCES community,
      verified_by uuid NOT NULL REFERENCES staff);
    ALTER TABLE need DROP CONSTRAINT need_kind_check;
    ALTER TABLE need ADD CONSTRAINT need_kind_check CHECK(kind IN
      ('pads','workshop','interpreters','wheelchair_repair','accessible_toilet','transport',
       'braille_materials','learning_kits','hygiene_kits','retention_support'));
    ALTER TABLE need ADD COLUMN community_id uuid REFERENCES community;
    CREATE TABLE resource_receipt (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), pledge_id uuid NOT NULL REFERENCES pledge,
      reference uuid NOT NULL, units integer NOT NULL CHECK(units>0),
      confirmed_by uuid NOT NULL REFERENCES staff, created timestamptz NOT NULL DEFAULT now(),
      UNIQUE(pledge_id,reference));
    CREATE TABLE stakeholder_organization (
      partner uuid PRIMARY KEY REFERENCES stakeholder, org uuid NOT NULL REFERENCES organization,
      verified_by uuid NOT NULL REFERENCES staff);
    CREATE TABLE reach_evidence (
      learner_id uuid NOT NULL REFERENCES learner_profile, program text NOT NULL
      CHECK(program IN ('rights','voice','access')),
      confirmed_by uuid NOT NULL REFERENCES staff, confirmed_at timestamptz NOT NULL DEFAULT now(),
      PRIMARY KEY(learner_id,program));
    CREATE TABLE reach_release (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), quarter date UNIQUE NOT NULL,
      children_band integer NOT NULL CHECK(children_band>=30 AND children_band%10=0),
      communities integer CHECK(communities>=3), schools integer NOT NULL CHECK(schools>=3),
      creator uuid NOT NULL REFERENCES staff, reviewer uuid REFERENCES staff CHECK(reviewer<>creator),
      published timestamptz, withdrawn boolean NOT NULL DEFAULT false, CHECK((published IS NULL)=(reviewer IS NULL)));
    CREATE TABLE resource_demand (
      school uuid NOT NULL REFERENCES organization, kind text NOT NULL
      CHECK(kind IN ('braille_materials','learning_kits','hygiene_kits')),
      day date NOT NULL, units integer NOT NULL CHECK(units BETWEEN 0 AND 1000000),
      recorded_by uuid NOT NULL REFERENCES staff, PRIMARY KEY(school,kind,day));
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute("""
        GRANT SELECT,INSERT,UPDATE ON community,school_community,reach_release,resource_demand,stakeholder_organization TO sauti_runtime;
        GRANT SELECT,INSERT ON resource_receipt,reach_evidence TO sauti_runtime;
        GRANT DELETE ON stakeholder_organization,reach_evidence TO sauti_runtime;
        """)


def downgrade():
    op.execute("""
    DROP TABLE resource_demand,reach_release,reach_evidence,stakeholder_organization,resource_receipt;
    DELETE FROM notification WHERE object_id IN (
      SELECT id FROM pledge WHERE need_id IN (SELECT id FROM need WHERE kind NOT IN ('pads','workshop'))
      UNION SELECT id FROM need WHERE kind NOT IN ('pads','workshop'));
    DELETE FROM pledge WHERE need_id IN (SELECT id FROM need WHERE kind NOT IN ('pads','workshop'));
    DELETE FROM invitation WHERE need_id IN (SELECT id FROM need WHERE kind NOT IN ('pads','workshop'));
    DELETE FROM need WHERE kind NOT IN ('pads','workshop');
    ALTER TABLE need DROP COLUMN community_id;
    ALTER TABLE need DROP CONSTRAINT need_kind_check;
    ALTER TABLE need ADD CONSTRAINT need_kind_check CHECK(kind IN ('pads','workshop'));
    DROP TABLE school_community,community;
    """)
