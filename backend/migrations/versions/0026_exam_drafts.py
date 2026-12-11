from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="0026"
down_revision="0025"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("exam_drafts",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("owner_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("subject_id",sa.Integer,sa.ForeignKey("subjects.id"),nullable=False),
        sa.Column("title",sa.String(160),nullable=False),
        sa.Column("payload",postgresql.JSONB,nullable=False),
        sa.Column("revision",sa.Integer,nullable=False,server_default="1"),
        sa.Column("updated_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.CheckConstraint("revision>0"))
    op.create_index("exam_drafts_owner_idx","exam_drafts",["owner_id","updated_at"])
def downgrade():
    op.drop_table("exam_drafts")
