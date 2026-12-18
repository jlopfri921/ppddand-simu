from alembic import op
import sqlalchemy as sa

revision = "0042"
down_revision = "0041"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("participants",sa.Column("absent",sa.Boolean,nullable=False,server_default=sa.false()))
    op.create_check_constraint("absence_before_start","participants","NOT absent OR (started_at IS NULL AND submitted_at IS NULL)")
    op.create_table("attendance_events",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("convocation_id",sa.Integer,nullable=False),
        sa.Column("position",sa.Integer,nullable=False),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("absent",sa.Boolean,nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["convocation_id","position"],["participants.convocation_id","participants.position"],ondelete="RESTRICT"))

def downgrade():
    op.drop_table("attendance_events")
    op.drop_constraint("absence_before_start","participants",type_="check")
    op.drop_column("participants","absent")
