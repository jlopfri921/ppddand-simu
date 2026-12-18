from alembic import op
import sqlalchemy as sa

revision = "0055"
down_revision = "0054"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("training_groups", sa.Column("grade_code", sa.String(24), nullable=True))
    op.create_check_constraint("training_group_grade_valid", "training_groups",
        "grade_code IS NULL OR grade_code IN ('primary_1','primary_2','primary_3','primary_4','primary_5','primary_6','eso_1','eso_2','eso_3','eso_4','bach_1','bach_2','other')")

def downgrade():
    op.drop_constraint("training_group_grade_valid", "training_groups", type_="check")
    op.drop_column("training_groups", "grade_code")
