from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="0034"
down_revision="0033"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("ai_batches",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("owner_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("subject_id",sa.Integer,sa.ForeignKey("subjects.id"),nullable=False),
        sa.Column("plan",postgresql.JSONB,nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
    op.create_table("ai_batch_items",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("batch_id",sa.Integer,sa.ForeignKey("ai_batches.id",ondelete="CASCADE"),nullable=False),
        sa.Column("position",sa.Integer,nullable=False),
        sa.Column("request",postgresql.JSONB,nullable=False),
        sa.Column("status",sa.String(16),nullable=False,server_default="pending"),
        sa.Column("attempts",sa.Integer,nullable=False,server_default="0"),
        sa.Column("question_id",sa.Integer,sa.ForeignKey("bank_questions.id")),
        sa.Column("error",sa.String(500)),
        sa.UniqueConstraint("batch_id","position"),
        sa.CheckConstraint("status IN ('pending','running','done','failed')"),
        sa.CheckConstraint("attempts>=0"))
def downgrade():
    op.drop_table("ai_batch_items")
    op.drop_table("ai_batches")
