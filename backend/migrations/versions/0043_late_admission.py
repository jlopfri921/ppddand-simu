from alembic import op
import sqlalchemy as sa
revision = "0043"
down_revision = "0042"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("late_admissions",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("convocation_id",sa.Integer,nullable=False),
        sa.Column("position",sa.Integer,nullable=False),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("justification",sa.String(500),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.Column("consumed_at",sa.DateTime(timezone=True)),
        sa.Column("revoked_at",sa.DateTime(timezone=True)),
        sa.Column("revoked_by",sa.Integer,sa.ForeignKey("teachers.id")),
        sa.ForeignKeyConstraint(["convocation_id","position"],["participants.convocation_id","participants.position"],ondelete="RESTRICT"))
    op.create_index("one_pending_late_admission","late_admissions",["convocation_id","position"],unique=True,postgresql_where=sa.text("consumed_at IS NULL AND revoked_at IS NULL"))

def downgrade():
    op.drop_table("late_admissions")
