from alembic import op
import sqlalchemy as sa
revision="0031"
down_revision="0030"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("exam_publication_events",
        sa.Column("id",sa.BigInteger,primary_key=True),
        sa.Column("version_id",sa.Integer,sa.ForeignKey("exam_versions.id"),nullable=False),
        sa.Column("actor_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("status",sa.String(24),nullable=False),
        sa.Column("note",sa.Text,nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('in_review','approved','published','returned','archived')"))
    op.create_index("exam_publication_version_idx","exam_publication_events",["version_id","id"])
def downgrade():
    op.drop_table("exam_publication_events")
