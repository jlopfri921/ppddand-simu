from alembic import op
import sqlalchemy as sa
revision="0028"
down_revision="0027"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("question_review_assignments",
        sa.Column("version_id",sa.Integer,sa.ForeignKey("bank_question_versions.id"),primary_key=True),
        sa.Column("reviewer_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("assigned_by",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("assigned_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
    op.create_index("question_review_assignments_reviewer_idx","question_review_assignments",["reviewer_id"])
def downgrade():
    op.drop_table("question_review_assignments")
