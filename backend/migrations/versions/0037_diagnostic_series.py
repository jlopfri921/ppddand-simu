from alembic import op
import sqlalchemy as sa

revision = "0037"
down_revision = "0036"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("diagnostic_series",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("year_id",sa.Integer,sa.ForeignKey("academic_years.id"),nullable=False),
        sa.Column("owner_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("title",sa.String(160),nullable=False),
        sa.Column("minimum_break_minutes",sa.Integer,nullable=False,server_default="0"),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.CheckConstraint("minimum_break_minutes BETWEEN 0 AND 240",name="diagnostic_break_valid"))
    op.add_column("evaluation_campaigns",sa.Column("series_id",sa.Integer,sa.ForeignKey("diagnostic_series.id")))
    op.add_column("evaluation_campaigns",sa.Column("day_number",sa.Integer))
    op.add_column("evaluation_campaigns",sa.Column("part_number",sa.Integer))
    op.create_check_constraint("diagnostic_campaign_slot","evaluation_campaigns",
        "(series_id IS NULL AND day_number IS NULL AND part_number IS NULL) OR "
        "(series_id IS NOT NULL AND day_number IS NOT NULL AND part_number IS NOT NULL "
        "AND day_number BETWEEN 1 AND 3 AND part_number BETWEEN 1 AND 2)")
    op.create_unique_constraint("diagnostic_unique_slot","evaluation_campaigns",["series_id","day_number","part_number"])

def downgrade():
    op.drop_constraint("diagnostic_unique_slot","evaluation_campaigns",type_="unique")
    op.drop_constraint("diagnostic_campaign_slot","evaluation_campaigns",type_="check")
    for col in ("part_number","day_number","series_id"):
        op.drop_column("evaluation_campaigns",col)
    op.drop_table("diagnostic_series")
