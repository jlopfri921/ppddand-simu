from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="0029"
down_revision="0028"
branch_labels=None
depends_on=None
def upgrade():
    op.add_column("question_review_events",sa.Column("checklist",postgresql.JSONB,nullable=False,server_default=sa.text("'{}'::jsonb")))
def downgrade():
    op.drop_column("question_review_events","checklist")
