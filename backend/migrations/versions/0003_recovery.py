from alembic import op
import sqlalchemy as sa
revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("admin_recovery",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("question",sa.String(200),nullable=False),
        sa.Column("answer_hash",sa.Text,nullable=False),
        sa.CheckConstraint("id=1",name="single_recovery"))
    op.create_table("recovery_codes",
        sa.Column("position",sa.Integer,primary_key=True),
        sa.Column("code_hash",sa.String(64),nullable=False,unique=True),
        sa.Column("used_at",sa.DateTime(timezone=True)),
        sa.CheckConstraint("position BETWEEN 1 AND 25",name="recovery_position"))
    op.create_table("security_audit",
        sa.Column("id",sa.BigInteger,primary_key=True),
        sa.Column("event",sa.String(100),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False))
def downgrade():
    for table in ("security_audit","recovery_codes","admin_recovery"):
        op.drop_table(table)
