"""Operational notification queue, shared limits, reviewed media and scheduler state."""

from alembic import op
from sqlalchemy import text

revision = "013"
down_revision = "012"


def upgrade():
    op.execute("""
    CREATE TABLE organization_mail (
      org uuid PRIMARY KEY REFERENCES organization, address_cipher bytea NOT NULL,
      creator uuid NOT NULL REFERENCES staff, reviewer uuid REFERENCES staff CHECK(reviewer<>creator),
      enabled boolean NOT NULL DEFAULT false, CHECK(NOT enabled OR reviewer IS NOT NULL));
    CREATE TABLE notification (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org uuid NOT NULL REFERENCES organization,
      kind text NOT NULL CHECK(kind IN ('need_approved','pledge_added','delivery_due','visit_due','delivery_overdue','need_cancelled','pledge_cancelled','pledge_completed')),
      object_id uuid NOT NULL, event_key text NOT NULL, created timestamptz NOT NULL DEFAULT now(),
      acknowledged timestamptz, email_state text NOT NULL DEFAULT 'pending'
      CHECK(email_state IN ('pending','sending','sent','tested','unknown','skipped')),
      email_changed timestamptz NOT NULL DEFAULT now(), UNIQUE(org,kind,object_id,event_key));
    CREATE INDEX notification_inbox ON notification(org,created DESC);
    CREATE INDEX notification_email ON notification(email_state,created);
    CREATE TABLE request_budget (
      minute bigint NOT NULL, subject text NOT NULL, attempts integer NOT NULL CHECK(attempts>0),
      PRIMARY KEY(minute,subject));
    CREATE TABLE job_status (
      name text PRIMARY KEY, last_success timestamptz NOT NULL DEFAULT now());
    CREATE TABLE media_asset (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), path text UNIQUE NOT NULL,
      format text NOT NULL CHECK(format IN ('audio','sign_tz','icon','captions','transcript')),
      mime text NOT NULL, sha256 text NOT NULL, size int NOT NULL CHECK(size BETWEEN 1 AND 5000000),
      data bytea NOT NULL CHECK(octet_length(data)=size),
      creator uuid NOT NULL REFERENCES staff, reviewer uuid REFERENCES staff CHECK(reviewer<>creator),
      source text NOT NULL, license text NOT NULL, created timestamptz NOT NULL DEFAULT now());
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute("""
        GRANT SELECT,INSERT,UPDATE ON organization_mail,notification,media_asset,job_status TO sauti_runtime;
        GRANT SELECT,INSERT,UPDATE,DELETE ON request_budget TO sauti_runtime;
        """)


def downgrade():
    op.execute("DROP TABLE media_asset,job_status,request_budget,notification,organization_mail")
