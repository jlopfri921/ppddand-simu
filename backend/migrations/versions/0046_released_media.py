from alembic import op
import sqlalchemy as sa
revision = "0046"
down_revision = "0045"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("released_media_transfers",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("candidate_id",sa.Integer,nullable=False),
        sa.Column("candidate_revision",sa.Integer,nullable=False),
        sa.Column("media_id",sa.Integer,sa.ForeignKey("bank_media.id",ondelete="RESTRICT"),nullable=False,unique=True),
        sa.Column("source_sha256",sa.String(64),nullable=False),
        sa.Column("kind",sa.String(8),nullable=False),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("justification",sa.String(2000),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["candidate_id","candidate_revision"],["released_review_events.candidate_id","released_review_events.revision"],ondelete="RESTRICT"),
        sa.UniqueConstraint("candidate_id","source_sha256","kind",name="uq_released_media_source"),
        sa.CheckConstraint("source_sha256 ~ '^[0-9a-f]{64}$'",name="released_media_hash"),
        sa.CheckConstraint("kind IN ('images','audio')",name="released_media_kind"))
def downgrade():
    op.drop_table("released_media_transfers")
