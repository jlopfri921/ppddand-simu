from alembic import op

revision="0062"
down_revision="0061"
branch_labels=None
depends_on=None

def upgrade():
    op.execute("""CREATE TABLE ollama_policy(
        id integer PRIMARY KEY CHECK(id=1), enabled boolean NOT NULL,
        correction boolean NOT NULL, models text[] NOT NULL,
        CHECK (NOT correction OR enabled))""")

def downgrade():
    op.drop_table("ollama_policy")
