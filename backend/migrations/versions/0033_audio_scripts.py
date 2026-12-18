from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="0033"
down_revision="0032"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("ai_audio_scripts",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("subject_id",sa.Integer,sa.ForeignKey("subjects.id"),nullable=False),
        sa.Column("owner_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("content",postgresql.JSONB,nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
def downgrade():
    op.drop_table("ai_audio_scripts")
