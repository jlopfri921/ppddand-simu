from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="0014"
down_revision="0013"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("rubrics",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("subject_id",sa.Integer,sa.ForeignKey("subjects.id"),nullable=False),
        sa.Column("owner_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False))
    op.create_table("rubric_versions",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("rubric_id",sa.Integer,sa.ForeignKey("rubrics.id"),nullable=False),
        sa.Column("version",sa.Integer,nullable=False),
        sa.Column("content",postgresql.JSONB,nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),
        sa.UniqueConstraint("rubric_id","version",name="unique_rubric_version"),
        sa.CheckConstraint("version>0",name="positive_rubric_version"))
def downgrade():
    op.drop_table("rubric_versions")
    op.drop_table("rubrics")
