from alembic import op

revision = "008"
down_revision = "007"


def upgrade():
    op.execute("""
CREATE TABLE subscription(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),endpoint uuid UNIQUE NOT NULL,topic text NOT NULL,
proof uuid NOT NULL,expiry date NOT NULL,state text NOT NULL DEFAULT 'pending',creator uuid REFERENCES staff NOT NULL);
CREATE TABLE sms_slot(subscription uuid REFERENCES subscription,day date,state text NOT NULL,PRIMARY KEY(subscription,day));
""")


def downgrade():
    op.execute("""DROP TABLE sms_slot,subscription""")
