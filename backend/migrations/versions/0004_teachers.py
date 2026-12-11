from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="0004"
down_revision="0003"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("teachers",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("idea_id",sa.String(100),nullable=False,unique=True),
        sa.Column("email",sa.String(254),nullable=False,unique=True),
        sa.Column("roles",postgresql.ARRAY(sa.String(30)),nullable=False),
        sa.Column("enabled",sa.Boolean,nullable=False,server_default=sa.true()),
        sa.Column("password_hash",sa.Text),
        sa.Column("activation_hash",sa.String(64),unique=True),
        sa.Column("activation_expires",sa.DateTime(timezone=True)))
    op.create_table("teacher_sessions",
        sa.Column("token_hash",sa.String(64),primary_key=True),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id",ondelete="CASCADE"),nullable=False),
        sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False))
    op.create_index("teacher_sessions_user","teacher_sessions",["teacher_id"])
def downgrade():
    op.drop_table("teacher_sessions")
    op.drop_table("teachers")
