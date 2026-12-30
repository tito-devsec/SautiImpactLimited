from alembic import op

revision = "003"
down_revision = "002"


def upgrade():
    op.execute("""
CREATE TABLE movement(id uuid PRIMARY KEY DEFAULT gen_random_uuid(), org uuid NOT NULL REFERENCES organization,
actor uuid NOT NULL REFERENCES staff, day date NOT NULL,kind text NOT NULL CHECK(kind IN ('opening','issue','loss','receipt')),
units int NOT NULL CHECK(units>0), created timestamptz DEFAULT now(), UNIQUE(org,id));
CREATE UNIQUE INDEX one_opening ON movement(org) WHERE kind='opening';
CREATE INDEX ledger ON movement(org,day);
CREATE TABLE day_close(org uuid REFERENCES organization,day date,open boolean NOT NULL,
unmet int NOT NULL CHECK(unmet>=0), PRIMARY KEY(org,day));
CREATE TABLE command(org uuid REFERENCES organization,actor uuid REFERENCES staff, key uuid,
operation text NOT NULL, digest text NOT NULL, response jsonb NOT NULL,created timestamptz DEFAULT now(),PRIMARY KEY(org,actor,key));
ALTER TABLE movement ENABLE ROW LEVEL SECURITY; ALTER TABLE movement FORCE ROW LEVEL SECURITY; CREATE POLICY tenant ON movement USING (org=nullif(current_setting('app.org',true),'')::uuid) WITH CHECK(org=nullif(current_setting('app.org',true),'')::uuid);
ALTER TABLE day_close ENABLE ROW LEVEL SECURITY; ALTER TABLE day_close FORCE ROW LEVEL SECURITY; CREATE POLICY tenant ON day_close USING (org=nullif(current_setting('app.org',true),'')::uuid) WITH CHECK(org=nullif(current_setting('app.org',true),'')::uuid);
ALTER TABLE command ENABLE ROW LEVEL SECURITY; ALTER TABLE command FORCE ROW LEVEL SECURITY; CREATE POLICY tenant ON command USING (org=nullif(current_setting('app.org',true),'')::uuid) WITH CHECK(org=nullif(current_setting('app.org',true),'')::uuid);""")


def downgrade():
    op.execute("""DROP TABLE command,day_close,movement""")
