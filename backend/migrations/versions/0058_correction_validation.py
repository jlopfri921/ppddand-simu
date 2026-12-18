from alembic import op
import sqlalchemy as sa

revision="0058"
down_revision="0057"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("correction_validation",
        sa.Column("convocation_id",sa.Integer,sa.ForeignKey("convocations.id",ondelete="CASCADE"),primary_key=True),
        sa.Column("validated_by",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("validated_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.Column("history_acknowledged",sa.Integer,nullable=False),
        sa.Column("note",sa.String(1000),nullable=False))

def downgrade():
    op.drop_table("correction_validation")
