from alembic import op

revision = "004"
down_revision = "003"


def upgrade():
    op.execute("""
CREATE TABLE need(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),school uuid REFERENCES organization NOT NULL,
kind text NOT NULL CHECK(kind IN ('pads','workshop')),topic text NOT NULL,units int NOT NULL CHECK(units>0),
due date NOT NULL, approved boolean NOT NULL DEFAULT false, creator uuid REFERENCES staff NOT NULL);
CREATE TABLE invitation(need_id uuid REFERENCES need,ngo uuid REFERENCES organization,PRIMARY KEY(need_id,ngo));
CREATE TABLE pledge(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),need_id uuid NOT NULL,ngo uuid NOT NULL,
units int NOT NULL CHECK(units>0),eta date NOT NULL,received int NOT NULL DEFAULT 0 CHECK(received BETWEEN 0 AND units),
FOREIGN KEY(need_id,ngo) REFERENCES invitation);
CREATE TABLE receipt(id uuid PRIMARY KEY REFERENCES movement, pledge_id uuid REFERENCES pledge NOT NULL,
reference uuid NOT NULL,UNIQUE(pledge_id,reference));""")


def downgrade():
    op.execute("""DROP TABLE receipt,pledge,invitation,need""")
