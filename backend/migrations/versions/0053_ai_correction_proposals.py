from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0053"
down_revision = "0052"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("ai_correction_proposals",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("convocation_id",sa.Integer(),nullable=False),
        sa.Column("position",sa.Integer(),nullable=False),
        sa.Column("question_id",sa.String(80),nullable=False),
        sa.Column("teacher_id",sa.Integer(),sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("source_revision",sa.Integer(),nullable=False),
        sa.Column("model",sa.String(160),nullable=False),
        sa.Column("levels",postgresql.JSONB(),nullable=False),
        sa.Column("justification",sa.String(2000),nullable=False),
        sa.Column("suggested_score",sa.Numeric(10,4),nullable=False),
        sa.Column("max_score",sa.Numeric(10,4),nullable=False),
        sa.Column("state",sa.String(16),nullable=False,server_default="pending"),
        sa.Column("reviewed_by",sa.Integer(),sa.ForeignKey("teachers.id"),nullable=True),
        sa.Column("reviewed_at",sa.DateTime(timezone=True),nullable=True),
        sa.Column("reviewed_levels",postgresql.JSONB(),nullable=True),
        sa.Column("result_revision",sa.Integer(),nullable=True),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["convocation_id","position","question_id"],
            ["correction_items.convocation_id","correction_items.position","correction_items.question_id"],ondelete="CASCADE"),
        sa.CheckConstraint("source_revision >= 0 AND max_score > 0 AND suggested_score >= 0 AND suggested_score <= max_score",name="ai_proposal_score_bounds"),
        sa.CheckConstraint("state IN ('pending','accepted','modified','rejected')",name="ai_proposal_state"),
        sa.CheckConstraint("jsonb_typeof(levels) = 'array' AND jsonb_array_length(levels) BETWEEN 1 AND 20",name="ai_proposal_levels"),
        sa.CheckConstraint("""(state = 'pending' AND reviewed_by IS NULL AND reviewed_at IS NULL AND reviewed_levels IS NULL AND result_revision IS NULL)
            OR (state = 'rejected' AND reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL AND reviewed_levels IS NULL AND result_revision IS NULL)
            OR (state IN ('accepted','modified') AND reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL AND reviewed_levels IS NOT NULL AND result_revision = source_revision + 1)""",name="ai_proposal_review_consistency"))
    op.create_index("ai_proposal_item_history","ai_correction_proposals",["convocation_id","position","question_id","created_at"])

def downgrade():
    op.drop_index("ai_proposal_item_history",table_name="ai_correction_proposals")
    op.drop_table("ai_correction_proposals")
