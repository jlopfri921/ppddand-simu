from alembic import op
import sqlalchemy as sa
revision="0007"
down_revision="0006"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("convocation_applicators",
        sa.Column("convocation_id",sa.Integer,sa.ForeignKey("convocations.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id"),primary_key=True))
    op.create_table("participants",
        sa.Column("convocation_id",sa.Integer,sa.ForeignKey("convocations.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("position",sa.Integer,primary_key=True),
        sa.Column("password_hash",sa.String(64),nullable=False),
        sa.Column("distributed",sa.Boolean,nullable=False,server_default=sa.false()),
        sa.CheckConstraint("position BETWEEN 1 AND 33",name="participant_position"))
def downgrade():
    op.drop_table("participants")
    op.drop_table("convocation_applicators")
