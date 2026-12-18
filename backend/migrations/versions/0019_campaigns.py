from alembic import op
import sqlalchemy as sa
revision="0019"
down_revision="0018"
branch_labels=None
depends_on=None
def upgrade():
    op.create_table("evaluation_campaigns",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("year_id",sa.Integer,sa.ForeignKey("academic_years.id"),nullable=False),
        sa.Column("subject_id",sa.Integer,sa.ForeignKey("subjects.id"),nullable=False),
        sa.Column("exam_version_id",sa.Integer,sa.ForeignKey("exam_versions.id"),nullable=False),
        sa.Column("owner_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("title",sa.String(160),nullable=False),
        sa.Column("duration_minutes",sa.Integer,nullable=False),
        sa.Column("mode",sa.String(20),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),
        sa.CheckConstraint("duration_minutes BETWEEN 5 AND 240"),
        sa.CheckConstraint("mode IN ('faithful','training')"))
    op.add_column("convocations",sa.Column("campaign_id",sa.Integer,sa.ForeignKey("evaluation_campaigns.id")))
    op.create_unique_constraint("one_group_per_campaign","convocations",["campaign_id","group_id"])
def downgrade():
    op.drop_constraint("one_group_per_campaign","convocations",type_="unique")
    op.drop_column("convocations","campaign_id")
    op.drop_table("evaluation_campaigns")
