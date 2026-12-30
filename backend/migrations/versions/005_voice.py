from alembic import op

revision = "005"
down_revision = "004"


def upgrade():
    op.execute("""
CREATE TABLE kiosk_pass(digest text PRIMARY KEY,org uuid NOT NULL REFERENCES organization,expires timestamptz NOT NULL);
CREATE TABLE suggestion(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),org uuid NOT NULL REFERENCES organization,
category text NOT NULL,receipt text UNIQUE NOT NULL,week date NOT NULL,stage text NOT NULL DEFAULT 'received',
action text NOT NULL DEFAULT 'pending');
""")


def downgrade():
    op.execute("""DROP TABLE suggestion,kiosk_pass""")
