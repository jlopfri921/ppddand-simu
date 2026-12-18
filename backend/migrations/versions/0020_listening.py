from alembic import op
import sqlalchemy as sa
revision="0020"
down_revision="0019"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("listening_plays",
        sa.Column("id",sa.BigInteger,primary_key=True),
        sa.Column("convocation_id",sa.Integer,sa.ForeignKey("convocations.id",ondelete="CASCADE"),nullable=False),
        sa.Column("position",sa.Integer,nullable=False),
        sa.Column("media_id",sa.Integer,sa.ForeignKey("bank_media.id"),nullable=False),
        sa.Column("started_at",sa.DateTime(timezone=True),nullable=False),
        sa.Column("next_allowed_at",sa.DateTime(timezone=True),nullable=False),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id")),
        sa.CheckConstraint("position BETWEEN 0 AND 33"),
        sa.CheckConstraint("(position=0 AND teacher_id IS NOT NULL) OR (position>0 AND teacher_id IS NULL)"))
    op.create_index("listening_scope_idx","listening_plays",["convocation_id","position","media_id"])
def downgrade():
    op.drop_table("listening_plays")
