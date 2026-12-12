from alembic import op
import sqlalchemy as sa
revision="0024"
down_revision="0023"
branch_labels=None
depends_on=None
def upgrade():
    op.add_column("listening_plays",sa.Column("unit_id",sa.String(8),nullable=False,server_default=""))
    op.create_index("listening_unit_scope_idx","listening_plays",["convocation_id","position","unit_id","media_id"])
def downgrade():
    op.drop_index("listening_unit_scope_idx",table_name="listening_plays")
    op.drop_column("listening_plays","unit_id")
