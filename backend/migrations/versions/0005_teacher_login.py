from alembic import op
import sqlalchemy as sa
revision="0005"
down_revision="0004"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("teacher_login_guard",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("failures",sa.Integer,nullable=False,server_default="0"),
        sa.Column("blocked_until",sa.DateTime(timezone=True)),
        sa.CheckConstraint("id=1",name="single_teacher_guard"))
    op.execute("INSERT INTO teacher_login_guard(id) VALUES (1)")
def downgrade():
    op.drop_table("teacher_login_guard")
