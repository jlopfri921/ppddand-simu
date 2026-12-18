from alembic import op
revision="0063"
down_revision="0062"
branch_labels=None
depends_on=None

def upgrade():
    op.execute("""CREATE TABLE discarded_exams(
        id integer PRIMARY KEY, owner_id integer NOT NULL REFERENCES teachers(id) ON DELETE CASCADE,
        subject_id integer NOT NULL REFERENCES subjects(id), title text NOT NULL,
        payload jsonb NOT NULL, deleted_at timestamptz NOT NULL DEFAULT now())""")
    op.execute("CREATE INDEX discarded_owner ON discarded_exams(owner_id,deleted_at)")
    op.execute("""CREATE TABLE teacher_workspace(
        owner_id integer NOT NULL REFERENCES teachers(id) ON DELETE CASCADE,
        area text NOT NULL, content jsonb NOT NULL, revision integer NOT NULL,
        PRIMARY KEY(owner_id,area))""")

def downgrade():
    op.drop_table("teacher_workspace")
    op.drop_table("discarded_exams")
