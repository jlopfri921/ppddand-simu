from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="0023"
down_revision="0022"
branch_labels=None
depends_on=None
def upgrade():
    op.add_column("student_answers",sa.Column("choices",postgresql.ARRAY(sa.Integer()),nullable=True))
    op.create_check_constraint("multiple_choice_exclusive","student_answers","choices IS NULL OR (choice IS NULL AND answer_text IS NULL AND cardinality(choices) BETWEEN 1 AND 8)")
def downgrade():
    op.drop_constraint("multiple_choice_exclusive","student_answers",type_="check")
    op.drop_column("student_answers","choices")
