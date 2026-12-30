from alembic import op

revision = "006"
down_revision = "005"


def upgrade():
    op.execute("""
CREATE TABLE lesson(id uuid PRIMARY KEY DEFAULT gen_random_uuid(),topic text NOT NULL,audience text NOT NULL,locale text NOT NULL,
title text NOT NULL,body text NOT NULL,source text NOT NULL,section text,valid_until date NOT NULL,
media jsonb NOT NULL,author uuid NOT NULL REFERENCES staff,reviewer uuid REFERENCES staff,CHECK(author<>reviewer));""")


def downgrade():
    op.execute("""DROP TABLE lesson""")
