from alembic import op

revision = "007"
down_revision = "006"


def upgrade():
    op.execute("""
CREATE TABLE assessment(org uuid REFERENCES organization,batch uuid,topic text,phase text NOT NULL,
attempted int NOT NULL CHECK(attempted>=0),correct int NOT NULL CHECK(correct BETWEEN 0 AND attempted),
skipped int NOT NULL CHECK(skipped>=0),PRIMARY KEY(org,batch,topic,phase));
ALTER TABLE assessment ENABLE ROW LEVEL SECURITY; ALTER TABLE assessment FORCE ROW LEVEL SECURITY; CREATE POLICY tenant ON assessment USING (org=nullif(current_setting('app.org',true),'')::uuid) WITH CHECK(org=nullif(current_setting('app.org',true),'')::uuid);""")


def downgrade():
    op.execute("""DROP TABLE assessment""")
