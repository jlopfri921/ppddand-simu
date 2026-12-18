from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0052"
down_revision = "0051"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("report_drafts",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("owner_id",sa.Integer(),sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("revision",sa.Integer(),nullable=False,server_default="1"),
        sa.Column("content",postgresql.JSONB(),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.Column("updated_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.CheckConstraint("revision > 0",name="report_draft_revision_positive"))
    op.create_index("report_draft_owner","report_drafts",["owner_id","updated_at"])

def downgrade():
    op.drop_index("report_draft_owner",table_name="report_drafts")
    op.drop_table("report_drafts")
