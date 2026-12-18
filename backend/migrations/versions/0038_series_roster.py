from alembic import op
import sqlalchemy as sa

revision = "0038"
down_revision = "0037"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("diagnostic_roster",
        sa.Column("series_id",sa.Integer,sa.ForeignKey("diagnostic_series.id"),primary_key=True),
        sa.Column("group_id",sa.Integer,sa.ForeignKey("training_groups.id"),primary_key=True),
        sa.Column("position",sa.Integer,primary_key=True),
        sa.Column("pseudonym",sa.String(40),nullable=False,unique=True),
        sa.CheckConstraint("position > 0",name="diagnostic_roster_position"))
    op.add_column("participants",sa.Column("roster_pseudonym",sa.String(40),sa.ForeignKey("diagnostic_roster.pseudonym")))
    op.create_unique_constraint("one_roster_identity_per_convocation","participants",["convocation_id","roster_pseudonym"])

def downgrade():
    op.drop_constraint("one_roster_identity_per_convocation","participants",type_="unique")
    op.drop_column("participants","roster_pseudonym")
    op.drop_table("diagnostic_roster")
