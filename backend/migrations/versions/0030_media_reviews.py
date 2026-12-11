from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="0030"
down_revision="0029"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("media_reviews",
        sa.Column("id",sa.BigInteger,primary_key=True),
        sa.Column("media_id",sa.Integer,sa.ForeignKey("bank_media.id"),nullable=False),
        sa.Column("reviewer_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("decision",sa.String(24),nullable=False),
        sa.Column("checklist",postgresql.JSONB,nullable=False),
        sa.Column("note",sa.Text,nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.CheckConstraint("decision IN ('validated','needs_changes')"))
    op.create_index("media_reviews_media_idx","media_reviews",["media_id","id"])
def downgrade():
    op.drop_table("media_reviews")
