from alembic import op
import sqlalchemy as sa
revision="0018"
down_revision="0017"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("bank_media",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("subject_id",sa.Integer,sa.ForeignKey("subjects.id"),nullable=False),
        sa.Column("owner_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("title",sa.String(160),nullable=False),
        sa.Column("mime_type",sa.String(40),nullable=False),
        sa.Column("sha256",sa.String(64),nullable=False),
        sa.Column("payload",sa.LargeBinary,nullable=False),
        sa.Column("description",sa.Text,nullable=False),
        sa.Column("transcript",sa.Text,nullable=False),
        sa.Column("source_note",sa.String(500),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),
        sa.CheckConstraint("mime_type IN ('image/png','image/jpeg','audio/wav')",name="media_type_allowlist"),
        sa.CheckConstraint("octet_length(payload) BETWEEN 1 AND 10485760",name="media_size_limit"))
    op.create_index("media_subject_idx","bank_media",["subject_id"])
def downgrade():
    op.drop_table("bank_media")
