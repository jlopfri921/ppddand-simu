from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="0016"
down_revision="0015"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("bank_questions",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("subject_id",sa.Integer,sa.ForeignKey("subjects.id"),nullable=False),
        sa.Column("owner_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False))
    op.create_table("bank_question_versions",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("question_id",sa.Integer,sa.ForeignKey("bank_questions.id"),nullable=False),
        sa.Column("version",sa.Integer,nullable=False),
        sa.Column("content",postgresql.JSONB,nullable=False),
        sa.Column("review_status",sa.String(20),nullable=False,server_default="draft"),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),
        sa.UniqueConstraint("question_id","version",name="unique_bank_question_version"),
        sa.CheckConstraint("version>0",name="positive_bank_version"),
        sa.CheckConstraint("review_status IN ('draft','in_review','validated','archived')",name="bank_review_status"))
    op.create_index("bank_subject_idx","bank_questions",["subject_id"])
def downgrade():
    op.drop_table("bank_question_versions")
    op.drop_table("bank_questions")
