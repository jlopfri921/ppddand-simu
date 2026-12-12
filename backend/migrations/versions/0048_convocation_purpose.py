from alembic import op
import sqlalchemy as sa

revision = "0048"
down_revision = "0047"
branch_labels = None
depends_on = None

def upgrade():
    # Existing convocations retain their historical technical status.
    op.add_column("convocations",sa.Column("purpose",sa.String(16),nullable=False,server_default="technical"))
    op.create_check_constraint("convocation_purpose","convocations","purpose IN ('technical','simulation')")

def downgrade():
    op.drop_constraint("convocation_purpose","convocations",type_="check")
    op.drop_column("convocations","purpose")
