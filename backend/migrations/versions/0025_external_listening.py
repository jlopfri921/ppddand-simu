from alembic import op
import sqlalchemy as sa
revision="0025"
down_revision="0024"
branch_labels=None
depends_on=None
def upgrade():
    op.add_column("listening_plays",sa.Column("external",sa.Boolean,nullable=False,server_default=sa.false()))
    op.add_column("listening_plays",sa.Column("finished_at",sa.DateTime(timezone=True)))
    op.create_index("one_external_play","listening_plays",["convocation_id"],unique=True,postgresql_where=sa.text("external AND finished_at IS NULL"))
def downgrade():
    op.drop_index("one_external_play",table_name="listening_plays")
    op.drop_column("listening_plays","finished_at")
    op.drop_column("listening_plays","external")
