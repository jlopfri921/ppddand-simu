from alembic import op
import sqlalchemy as sa
revision="0010"
down_revision="0009"
branch_labels=None
depends_on=None
def upgrade():
    op.add_column("participants",sa.Column("submitted_at",sa.DateTime(timezone=True)))
    op.create_table("student_answers",
        sa.Column("convocation_id",sa.Integer,primary_key=True),
        sa.Column("position",sa.Integer,primary_key=True),
        sa.Column("question_id",sa.String(80),primary_key=True),
        sa.Column("choice",sa.Integer),
        sa.Column("review",sa.Boolean,nullable=False,server_default=sa.false()),
        sa.Column("updated_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["convocation_id","position"],["participants.convocation_id","participants.position"],ondelete="CASCADE"))
def downgrade():
    op.drop_table("student_answers")
    op.drop_column("participants","submitted_at")
