from alembic import op
import sqlalchemy as sa
revision="0027"
down_revision="0026"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("question_review_events",
        sa.Column("id",sa.BigInteger,primary_key=True),
        sa.Column("version_id",sa.Integer,sa.ForeignKey("bank_question_versions.id"),nullable=False),
        sa.Column("actor_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("previous_status",sa.String(24),nullable=False),
        sa.Column("next_status",sa.String(24),nullable=False),
        sa.Column("note",sa.Text,nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
    op.create_index("question_review_events_version_idx","question_review_events",["version_id","id"])
def downgrade():
    op.drop_table("question_review_events")
