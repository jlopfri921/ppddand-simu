from alembic import op
import sqlalchemy as sa
revision="0011"
down_revision="0010"
branch_labels=None
depends_on=None
def upgrade():
    op.add_column("participants",sa.Column("locked",sa.Boolean,nullable=False,server_default=sa.false()))
    op.add_column("participants",sa.Column("last_seen",sa.DateTime(timezone=True)))
    op.add_column("participants",sa.Column("started_at",sa.DateTime(timezone=True)))
    op.add_column("participants",sa.Column("finish_reason",sa.String(20)))
    op.create_table("application_incidents",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("convocation_id",sa.Integer,sa.ForeignKey("convocations.id",ondelete="CASCADE"),nullable=False),
        sa.Column("position",sa.Integer),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("category",sa.String(30),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),
        sa.Column("resolved_at",sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(["convocation_id","position"],["participants.convocation_id","participants.position"],ondelete="CASCADE"))
def downgrade():
    op.drop_table("application_incidents")
    for col in ("finish_reason","started_at","last_seen","locked"):op.drop_column("participants",col)
