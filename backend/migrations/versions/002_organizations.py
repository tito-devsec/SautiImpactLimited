from alembic import op

revision = "002"
down_revision = "001"


def upgrade():
    op.execute("""
CREATE TABLE organization(
id uuid PRIMARY KEY DEFAULT gen_random_uuid(),kind text NOT NULL CHECK(kind IN ('school','ngo')),
name text NOT NULL, district text NOT NULL,mode text CHECK(mode IN ('boarding','day','mixed')),
verified boolean NOT NULL DEFAULT false, UNIQUE(name,district),
CHECK((kind='school')=(mode IS NOT NULL)));
CREATE TABLE membership(
org uuid REFERENCES organization,staff_id uuid REFERENCES staff,
role text NOT NULL CHECK(role IN ('head','matron','teacher','safeguarding','coordinator')),
PRIMARY KEY(org,staff_id));""")


def downgrade():
    op.execute("""DROP TABLE membership,organization""")
