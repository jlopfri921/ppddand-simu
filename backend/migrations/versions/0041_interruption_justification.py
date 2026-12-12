from alembic import op
import sqlalchemy as sa

revision = "0041"
down_revision = "0040"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("attempt_interruptions",sa.Column("justification",sa.String(500),nullable=True))

def downgrade():
    op.drop_column("attempt_interruptions","justification")
