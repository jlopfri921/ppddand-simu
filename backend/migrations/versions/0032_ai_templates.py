from alembic import op
import sqlalchemy as sa
revision="0032"
down_revision="0031"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("ai_template_versions",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("subject_id",sa.Integer,sa.ForeignKey("subjects.id"),nullable=False),
        sa.Column("profile",sa.String(80),nullable=False),
        sa.Column("version",sa.Integer,nullable=False),
        sa.Column("instructions",sa.Text,nullable=False),
        sa.Column("author_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.UniqueConstraint("subject_id","profile","version"),
        sa.CheckConstraint("version>0"))
def downgrade():
    op.drop_table("ai_template_versions")
