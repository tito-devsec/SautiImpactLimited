"""Separate verified contact and delivery data from school records."""

from alembic import op
from sqlalchemy import text

revision = "010"
down_revision = "009"


def upgrade():
    op.execute("""
    CREATE TABLE sms_contact (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      phone_key text UNIQUE NOT NULL,
      phone_cipher bytea,
      audience text NOT NULL CHECK(audience IN ('10-13','14-17','18-24')),
      recipient text NOT NULL CHECK(recipient IN ('guardian_managed','child_managed','adult_self')),
      locale text NOT NULL CHECK(locale IN ('sw','en')),
      topics text[] NOT NULL CHECK(cardinality(topics) BETWEEN 1 AND 2 AND topics <@ ARRAY['rights','hygiene']::text[]),
      proof uuid NOT NULL UNIQUE,
      consent_version text NOT NULL,
      expiry date NOT NULL,
      state text NOT NULL DEFAULT 'pending' CHECK(state IN ('pending','active','paused','revoked')),
      creator uuid NOT NULL REFERENCES staff,
      reviewer uuid REFERENCES staff CHECK(reviewer<>creator),
      withdrawal_key text UNIQUE NOT NULL,
      created timestamptz NOT NULL DEFAULT now(),
      changed timestamptz NOT NULL DEFAULT now(),
      CHECK((audience='18-24')=(recipient='adult_self')),
      CHECK(state<>'active' OR (reviewer IS NOT NULL AND phone_cipher IS NOT NULL)));
    CREATE TABLE sms_template (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), lesson uuid NOT NULL REFERENCES lesson,
      body text NOT NULL CHECK(length(body) BETWEEN 5 AND 120),
      creator uuid NOT NULL REFERENCES staff, reviewer uuid REFERENCES staff CHECK(reviewer<>creator),
      active boolean NOT NULL DEFAULT false, CHECK(NOT active OR reviewer IS NOT NULL));
    CREATE TABLE sms_delivery (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
      contact uuid NOT NULL REFERENCES sms_contact,
      template uuid NOT NULL REFERENCES sms_template,
      day date NOT NULL,
      mode text NOT NULL CHECK(mode IN ('test','live')),
      state text NOT NULL CHECK(state IN ('sending','unknown','accepted','delivered','failed','rejected','tested','cancelled')),
      provider_id text UNIQUE,
      provider_status text,
      created timestamptz NOT NULL DEFAULT now(),
      updated timestamptz NOT NULL DEFAULT now(),
      UNIQUE(contact,day));
    CREATE INDEX sms_delivery_reconcile ON sms_delivery(state,updated);
    CREATE TABLE sms_join_invite (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), secret text UNIQUE NOT NULL,
      creator uuid NOT NULL REFERENCES staff, expiry timestamptz NOT NULL, used boolean NOT NULL DEFAULT false);
    CREATE TABLE sms_optout (
      phone_key text PRIMARY KEY,
      at_time timestamptz NOT NULL DEFAULT now());
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute("""
        GRANT SELECT,INSERT,UPDATE ON sms_contact,sms_template,sms_delivery,sms_join_invite TO sauti_runtime;
        GRANT SELECT,INSERT ON sms_optout TO sauti_runtime;
        """)


def downgrade():
    op.execute("DROP TABLE sms_optout,sms_join_invite,sms_delivery,sms_template,sms_contact")
