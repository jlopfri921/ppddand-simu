from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision = "0044"
down_revision = "0043"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("released_imports",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("owner_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("source_sha256",sa.String(64),nullable=False),
        sa.Column("title",sa.String(160),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.UniqueConstraint("owner_id","source_sha256",name="uq_released_owner_source"),
        sa.CheckConstraint("source_sha256 ~ '^[0-9a-f]{64}$'",name="released_source_hash"))
    op.create_table("released_candidates",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("import_id",sa.Integer,sa.ForeignKey("released_imports.id",ondelete="RESTRICT"),nullable=False),
        sa.Column("candidate_key",sa.String(64),nullable=False),
        sa.Column("source_item_id",sa.String(160),nullable=False),
        sa.Column("variant",sa.String(16),nullable=False),
        sa.Column("link_status",sa.String(32),nullable=False),
        sa.Column("evidence",postgresql.JSONB,nullable=False),
        sa.Column("review_status",sa.String(16),nullable=False,server_default="pending"),
        sa.Column("rights_status",sa.String(16),nullable=False,server_default="unverified"),
        sa.Column("revision",sa.Integer,nullable=False,server_default="1"),
        sa.UniqueConstraint("import_id","candidate_key",name="uq_released_candidate"),
        sa.CheckConstraint("candidate_key ~ '^[0-9a-f]{64}$'",name="released_candidate_hash"),
        sa.CheckConstraint("variant IN ('ordinary','adapted','unknown')",name="released_variant"),
        sa.CheckConstraint("link_status IN ('candidate_pair','ambiguous','missing_counterpart')",name="released_link_status"),
        sa.CheckConstraint("review_status IN ('pending','reviewed','rejected')",name="released_review_status"),
        sa.CheckConstraint("rights_status IN ('unverified','permitted','restricted')",name="released_rights_status"),
        sa.CheckConstraint("revision > 0",name="released_revision"))
    op.create_table("released_review_events",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("candidate_id",sa.Integer,sa.ForeignKey("released_candidates.id",ondelete="RESTRICT"),nullable=False),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("revision",sa.Integer,nullable=False),
        sa.Column("review_status",sa.String(16),nullable=False),
        sa.Column("rights_status",sa.String(16),nullable=False),
        sa.Column("note",sa.String(2000),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.UniqueConstraint("candidate_id","revision",name="uq_released_review_revision"))
    op.create_index("ix_released_review_import","released_candidates",["import_id","review_status"])

def downgrade():
    op.drop_table("released_review_events")
    op.drop_table("released_candidates")
    op.drop_table("released_imports")
