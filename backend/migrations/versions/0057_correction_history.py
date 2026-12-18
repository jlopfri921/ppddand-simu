from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision="0057"
down_revision="0056"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("correction_history",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("convocation_id",sa.Integer,sa.ForeignKey("convocations.id",ondelete="CASCADE"),nullable=False),
        sa.Column("position",sa.Integer,nullable=False),
        sa.Column("kind",sa.String(12),nullable=False),
        sa.Column("item_id",sa.String(80),nullable=False),
        sa.Column("revision",sa.Integer,nullable=False),
        sa.Column("teacher_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("previous_levels",JSONB),
        sa.Column("new_levels",JSONB,nullable=False),
        sa.Column("previous_score",sa.Numeric(12,4)),
        sa.Column("new_score",sa.Numeric(12,4),nullable=False),
        sa.Column("previous_teacher_id",sa.Integer,sa.ForeignKey("teachers.id")),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.UniqueConstraint("convocation_id","position","kind","item_id","revision",name="correction_history_revision"),
        sa.CheckConstraint("kind IN ('individual','grouped')",name="correction_history_kind"))

def downgrade():
    op.drop_table("correction_history")
