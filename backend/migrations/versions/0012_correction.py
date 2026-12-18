from alembic import op
import sqlalchemy as sa
revision="0012"
down_revision="0011"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("convocation_correctors",
        sa.Column("convocation_id",sa.Integer,sa.ForeignKey("convocations.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id"),primary_key=True))
    op.create_table("correction_items",
        sa.Column("convocation_id",sa.Integer,primary_key=True),
        sa.Column("position",sa.Integer,primary_key=True),
        sa.Column("question_id",sa.String(80),primary_key=True),
        sa.Column("status",sa.String(20),nullable=False),
        sa.Column("score",sa.Numeric(10,4)),
        sa.Column("max_score",sa.Numeric(10,4),nullable=False),
        sa.ForeignKeyConstraint(["convocation_id","position"],["participants.convocation_id","participants.position"],ondelete="CASCADE"),
        sa.CheckConstraint("status IN ('correct','incorrect','omitted','pending')",name="correction_status"),
        sa.CheckConstraint("max_score>=0 AND (score IS NULL OR (score>=0 AND score<=max_score))",name="correction_score_range"))
    op.create_table("correction_runs",
        sa.Column("convocation_id",sa.Integer,sa.ForeignKey("convocations.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
def downgrade():
    op.drop_table("correction_runs")
    op.drop_table("correction_items")
    op.drop_table("convocation_correctors")
