from alembic import op
import sqlalchemy as sa

revision="0056"
down_revision="0055"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("correction_tasks",
        sa.Column("convocation_id",sa.Integer,sa.ForeignKey("convocations.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("position",sa.Integer,primary_key=True),
        sa.Column("kind",sa.String(12),primary_key=True),
        sa.Column("item_id",sa.String(80),primary_key=True),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.CheckConstraint("kind IN ('individual','grouped')",name="correction_task_kind"),
        sa.CheckConstraint("position > 0",name="correction_task_position"))
    op.create_index("correction_tasks_teacher","correction_tasks",["convocation_id","teacher_id"])

def downgrade():
    op.drop_table("correction_tasks")
