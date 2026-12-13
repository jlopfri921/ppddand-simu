from alembic import op
import sqlalchemy as sa

revision="0060"
down_revision="0059"
branch_labels=None
depends_on=None

def upgrade():
    op.add_column("teachers",sa.Column("login_failures",sa.Integer(),nullable=False,server_default="0"))
    op.add_column("teachers",sa.Column("login_blocked_until",sa.DateTime(timezone=True)))
    op.create_check_constraint("ck_teacher_login_failures","teachers","login_failures BETWEEN 0 AND 10")

def downgrade():
    op.drop_constraint("ck_teacher_login_failures","teachers",type_="check")
    op.drop_column("teachers","login_blocked_until")
    op.drop_column("teachers","login_failures")
