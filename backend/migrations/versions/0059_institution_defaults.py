from alembic import op
import sqlalchemy as sa

revision="0059"
down_revision="0058"
branch_labels=None
depends_on=None

def upgrade():
    op.add_column("institution",sa.Column("default_duration_minutes",sa.Integer(),nullable=False,server_default="60"))
    op.add_column("institution",sa.Column("default_visual_template",sa.String(16),nullable=False,server_default="modern"))
    op.create_check_constraint("ck_institution_default_duration","institution","default_duration_minutes BETWEEN 5 AND 240")
    op.create_check_constraint("ck_institution_default_template","institution","default_visual_template IN ('classic','modern')")

def downgrade():
    op.drop_constraint("ck_institution_default_template","institution",type_="check")
    op.drop_constraint("ck_institution_default_duration","institution",type_="check")
    op.drop_column("institution","default_visual_template")
    op.drop_column("institution","default_duration_minutes")
