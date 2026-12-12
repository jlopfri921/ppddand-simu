from alembic import op
import sqlalchemy as sa
revision="0021"
down_revision="0020"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("listening_recoveries",
        sa.Column("play_id",sa.BigInteger,sa.ForeignKey("listening_plays.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("incident_id",sa.Integer,sa.ForeignKey("application_incidents.id",ondelete="CASCADE"),nullable=False,unique=True),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False))
def downgrade():
    op.drop_table("listening_recoveries")
