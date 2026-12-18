from alembic import op
import sqlalchemy as sa
revision = "0045"
down_revision = "0044"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("released_bank_transfers",
        sa.Column("candidate_id",sa.Integer,sa.ForeignKey("released_candidates.id",ondelete="RESTRICT"),primary_key=True),
        sa.Column("candidate_revision",sa.Integer,nullable=False),
        sa.Column("question_id",sa.Integer,sa.ForeignKey("bank_questions.id",ondelete="RESTRICT"),nullable=False,unique=True),
        sa.Column("version_id",sa.Integer,sa.ForeignKey("bank_question_versions.id",ondelete="RESTRICT"),nullable=False,unique=True),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("justification",sa.String(2000),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["candidate_id","candidate_revision"],["released_review_events.candidate_id","released_review_events.revision"],ondelete="RESTRICT"),
        sa.CheckConstraint("candidate_revision > 1",name="released_transfer_reviewed"))
def downgrade():
    op.drop_table("released_bank_transfers")
