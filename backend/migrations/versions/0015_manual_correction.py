from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
revision="0015"
down_revision="0014"
branch_labels=None
depends_on=None
def upgrade():
    op.drop_constraint("correction_status","correction_items",type_="check")
    op.create_check_constraint("correction_status","correction_items","status IN ('correct','incorrect','omitted','pending','partial')")
    op.add_column("correction_items",sa.Column("manual_levels",postgresql.JSONB))
    op.add_column("correction_items",sa.Column("corrected_by",sa.Integer,sa.ForeignKey("teachers.id")))
    op.add_column("correction_items",sa.Column("corrected_at",sa.DateTime(timezone=True)))
    op.add_column("correction_items",sa.Column("revision",sa.Integer,nullable=False,server_default="0"))
def downgrade():
    op.execute("UPDATE correction_items SET status='pending',score=NULL WHERE manual_levels IS NOT NULL")
    for c in ("revision","corrected_at","corrected_by","manual_levels"):op.drop_column("correction_items",c)
    op.drop_constraint("correction_status","correction_items",type_="check")
    op.create_check_constraint("correction_status","correction_items","status IN ('correct','incorrect','omitted','pending')")
