from alembic import op
import sqlalchemy as sa
revision="0006"
down_revision="0005"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("convocations",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("group_id",sa.Integer,sa.ForeignKey("training_groups.id"),nullable=False),
        sa.Column("subject_id",sa.Integer,sa.ForeignKey("subjects.id"),nullable=False),
        sa.Column("created_by",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("title",sa.String(160),nullable=False),
        sa.Column("part",sa.String(80),nullable=False),
        sa.Column("scheduled_at",sa.DateTime(timezone=True),nullable=False),
        sa.Column("duration_minutes",sa.Integer,nullable=False),
        sa.Column("status",sa.String(20),nullable=False,server_default="draft"),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.CheckConstraint("duration_minutes BETWEEN 5 AND 240",name="valid_duration"),
        sa.CheckConstraint("status IN ('draft','cancelled')",name="initial_convocation_status"))
    op.create_index("convocations_schedule","convocations",["scheduled_at"])
def downgrade():
    op.drop_table("convocations")
