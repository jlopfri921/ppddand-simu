from alembic import op
import sqlalchemy as sa

revision="0061"
down_revision="0060"
branch_labels=None
depends_on=None

def upgrade():
    op.add_column("participants",sa.Column("login_failures",sa.Integer(),nullable=False,server_default="0"))
    op.add_column("participants",sa.Column("login_blocked_until",sa.DateTime(timezone=True)))
    op.create_check_constraint("ck_participant_login_failures","participants","login_failures BETWEEN 0 AND 10")
    op.create_table("invalid_auth_guard",
        sa.Column("scope",sa.String(24),primary_key=True),
        sa.Column("failures",sa.Integer(),nullable=False,server_default="0"),
        sa.Column("blocked_until",sa.DateTime(timezone=True)),
        sa.CheckConstraint("scope IN ('activation','student')",name="ck_invalid_auth_scope"),
        sa.CheckConstraint("failures BETWEEN 0 AND 30",name="ck_invalid_auth_failures"))
    op.execute("INSERT INTO invalid_auth_guard(scope) VALUES ('activation'),('student')")

def downgrade():
    op.drop_table("invalid_auth_guard")
    op.drop_constraint("ck_participant_login_failures","participants",type_="check")
    op.drop_column("participants","login_blocked_until")
    op.drop_column("participants","login_failures")
