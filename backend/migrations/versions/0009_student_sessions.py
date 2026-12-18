from alembic import op
import sqlalchemy as sa
revision="0009"
down_revision="0008"
branch_labels=None
depends_on=None

def upgrade():
    op.drop_constraint("initial_convocation_status","convocations",type_="check")
    op.create_check_constraint("convocation_status","convocations","status IN ('draft','cancelled','open','closed')")
    op.add_column("convocations",sa.Column("opened_at",sa.DateTime(timezone=True)))
    op.add_column("convocations",sa.Column("closed_at",sa.DateTime(timezone=True)))
    op.create_table("student_sessions",
        sa.Column("token_hash",sa.String(64),primary_key=True),
        sa.Column("convocation_id",sa.Integer,nullable=False),
        sa.Column("position",sa.Integer,nullable=False),
        sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False),
        sa.ForeignKeyConstraint(["convocation_id","position"],["participants.convocation_id","participants.position"],ondelete="CASCADE"),
        sa.UniqueConstraint("convocation_id","position",name="one_student_session"))
def downgrade():
    op.drop_table("student_sessions")
    op.execute("UPDATE convocations SET status='cancelled' WHERE status IN ('open','closed')")
    op.drop_column("convocations","closed_at")
    op.drop_column("convocations","opened_at")
    op.drop_constraint("convocation_status","convocations",type_="check")
    op.create_check_constraint("initial_convocation_status","convocations","status IN ('draft','cancelled')")
