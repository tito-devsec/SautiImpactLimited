"""Publish safe event summaries and isolate stakeholder accounts."""

from alembic import op
from sqlalchemy import text

revision = "018"
down_revision = "017"


def upgrade():
    op.execute("""
    CREATE TABLE stakeholder (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(), account uuid UNIQUE REFERENCES staff,
        profile_cipher bytea NOT NULL, active boolean DEFAULT true NOT NULL,
        created timestamptz DEFAULT now() NOT NULL);
    CREATE TABLE stakeholder_invitation (
        invite uuid PRIMARY KEY REFERENCES staff_invite ON DELETE CASCADE,
        partner uuid NOT NULL UNIQUE REFERENCES stakeholder);
    CREATE TABLE visit_publication (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(), event_id uuid UNIQUE NOT NULL REFERENCES accessible_event,
        revision integer NOT NULL, summary jsonb NOT NULL);
    CREATE TABLE public_request (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(), kind text NOT NULL,
        partner uuid REFERENCES stakeholder, visit uuid REFERENCES visit_publication,
        payload_cipher bytea NOT NULL, status text NOT NULL DEFAULT 'submitted'
        CHECK(status IN ('submitted','in_review','approved','declined','closed')),
        created timestamptz NOT NULL DEFAULT now(), updated timestamptz NOT NULL DEFAULT now());
    CREATE INDEX public_request_owner ON public_request(partner,created DESC);
    CREATE TABLE public_article (
        id uuid PRIMARY KEY DEFAULT gen_random_uuid(), category text NOT NULL,
        content jsonb NOT NULL, author uuid NOT NULL REFERENCES staff,
        reviewer uuid REFERENCES staff CHECK(reviewer<>author), published timestamptz);
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute("""
        GRANT SELECT,INSERT,UPDATE ON stakeholder,public_request,visit_publication,public_article,stakeholder_invitation TO sauti_runtime;
        GRANT DELETE ON stakeholder_invitation,public_request TO sauti_runtime;
        """)


def downgrade():
    op.execute(
        "DROP TABLE public_article,public_request,visit_publication,stakeholder_invitation,stakeholder"
    )
