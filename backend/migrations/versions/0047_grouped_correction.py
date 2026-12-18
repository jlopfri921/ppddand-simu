from alembic import op
import sqlalchemy as sa
revision = "0047"
down_revision = "0046"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("grouped_correction_items",
        sa.Column("convocation_id",sa.Integer,sa.ForeignKey("convocations.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("position",sa.Integer,primary_key=True),
        sa.Column("group_id",sa.String(40),primary_key=True),
        sa.Column("status",sa.String(12),nullable=False),
        sa.Column("score",sa.Numeric(12,4),nullable=True),
        sa.Column("max_score",sa.Numeric(12,4),nullable=False),
        sa.Column("manual_levels",sa.JSON,nullable=True),
        sa.Column("corrected_by",sa.Integer,sa.ForeignKey("teachers.id"),nullable=True),
        sa.Column("corrected_at",sa.DateTime(timezone=True),nullable=True),
        sa.Column("revision",sa.Integer,nullable=False,server_default="0"),
        sa.CheckConstraint("max_score > 0 AND revision >= 0",name="grouped_positive_maximum"),
        sa.CheckConstraint("score IS NULL OR (score >= 0 AND score <= max_score)",name="grouped_score_bounds"),
        sa.CheckConstraint("status IN ('pending','omitted','correct','incorrect','partial')",name="grouped_status"),
        sa.CheckConstraint("(status = 'pending') = (score IS NULL)",name="grouped_pending_score"))

def downgrade():
    op.drop_table("grouped_correction_items")
