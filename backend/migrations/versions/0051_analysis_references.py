from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0051"
down_revision = "0050"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("analysis_references",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("reference_key",sa.String(64),nullable=False),
        sa.Column("revision",sa.Integer(),nullable=False),
        sa.Column("subject_id",sa.Integer(),sa.ForeignKey("subjects.id"),nullable=False),
        sa.Column("created_by",sa.Integer(),sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("content",postgresql.JSONB(),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.UniqueConstraint("reference_key","revision",name="analysis_reference_revision_unique"),
        sa.CheckConstraint("revision > 0",name="analysis_reference_revision_positive"))
    op.create_index("analysis_reference_subject","analysis_references",["subject_id"])

def downgrade():
    op.drop_index("analysis_reference_subject",table_name="analysis_references")
    op.drop_table("analysis_references")
