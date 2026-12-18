from alembic import op
import sqlalchemy as sa
revision="0013"
down_revision="0012"
branch_labels=None
depends_on=None
def upgrade():
    op.add_column("student_answers",sa.Column("answer_text",sa.Text))
    op.create_check_constraint("answer_text_length","student_answers","answer_text IS NULL OR char_length(answer_text)<=8000")
    op.create_check_constraint("answer_one_kind","student_answers","choice IS NULL OR answer_text IS NULL")
def downgrade():
    op.drop_constraint("answer_one_kind","student_answers",type_="check")
    op.drop_constraint("answer_text_length","student_answers",type_="check")
    op.drop_column("student_answers","answer_text")
