from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="0017"
down_revision="0016"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("bank_stimuli",sa.Column("id",sa.Integer,primary_key=True),sa.Column("subject_id",sa.Integer,sa.ForeignKey("subjects.id"),nullable=False),sa.Column("owner_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False))
    op.create_table("bank_stimulus_versions",sa.Column("id",sa.Integer,primary_key=True),sa.Column("stimulus_id",sa.Integer,sa.ForeignKey("bank_stimuli.id"),nullable=False),sa.Column("version",sa.Integer,nullable=False),sa.Column("content",postgresql.JSONB,nullable=False),sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),sa.UniqueConstraint("stimulus_id","version"),sa.CheckConstraint("version>0"))
    op.add_column("bank_question_versions",sa.Column("stimulus_version_id",sa.Integer,sa.ForeignKey("bank_stimulus_versions.id")))
def downgrade():
    op.drop_column("bank_question_versions","stimulus_version_id")
    op.drop_table("bank_stimulus_versions")
    op.drop_table("bank_stimuli")
