from alembic import op
import sqlalchemy as sa

revision = "0050"
down_revision = "0049"
branch_labels = None
depends_on = None

def upgrade():
    # The modern template preserves the existing student interface.
    op.add_column("convocations", sa.Column("visual_template", sa.String(16), nullable=False, server_default="modern"))
    op.create_check_constraint("convocation_visual_template", "convocations", "visual_template IN ('classic','modern')")

def downgrade():
    op.drop_constraint("convocation_visual_template", "convocations", type_="check")
    op.drop_column("convocations", "visual_template")
