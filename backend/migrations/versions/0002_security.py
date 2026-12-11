from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("admin_credentials",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("password_hash",sa.Text,nullable=False),
        sa.Column("configured",sa.Boolean,nullable=False,server_default=sa.false()),
        sa.CheckConstraint("id = 1",name="single_admin"))
    op.create_table("admin_sessions",
        sa.Column("token_hash",sa.String(64),primary_key=True),
        sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False))
    op.create_table("admin_login_guard",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("failures",sa.Integer,nullable=False,server_default="0"),
        sa.Column("blocked_until",sa.DateTime(timezone=True),nullable=True),
        sa.CheckConstraint("id = 1",name="single_guard"))
    op.execute("INSERT INTO admin_login_guard (id) VALUES (1)")

def downgrade():
    for table in ("admin_login_guard","admin_sessions","admin_credentials"):
        op.drop_table(table)
