"""Bind approved school applications to one-use staff invitations."""

from alembic import op
from sqlalchemy import text

revision = "021"
down_revision = "020"


def upgrade():
    op.execute("""
    CREATE TABLE school_invitation (
        invite uuid PRIMARY KEY REFERENCES staff_invite ON DELETE CASCADE,
        application uuid UNIQUE REFERENCES public_request ON DELETE SET NULL,
        school uuid NOT NULL REFERENCES organization,
        role text NOT NULL CHECK(role IN ('head','teacher','matron','safeguarding'))
    );
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute("GRANT SELECT, INSERT ON school_invitation TO sauti_runtime")


def downgrade():
    op.execute("""
    DELETE FROM staff_invite WHERE claimed IS NULL AND id IN (SELECT invite FROM school_invitation);
    DROP TABLE school_invitation;
    """)
