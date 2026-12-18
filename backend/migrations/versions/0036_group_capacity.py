from alembic import op

revision = "0036"
down_revision = "0035"
branch_labels = None
depends_on = None

def upgrade():
    op.drop_constraint("valid_capacity","training_groups",type_="check")
    op.create_check_constraint("valid_capacity","training_groups","capacity > 0")
    op.alter_column("training_groups","capacity",server_default="30")
    op.drop_constraint("participant_position","participants",type_="check")
    op.create_check_constraint("participant_position","participants","position > 0")
    op.execute("UPDATE training_groups SET capacity_reason='administrative' WHERE capacity BETWEEN 31 AND 33 AND capacity_reason IS NULL")

def downgrade():
    op.drop_constraint("participant_position","participants",type_="check")
    op.create_check_constraint("participant_position","participants","position BETWEEN 1 AND 33")
    op.drop_constraint("valid_capacity","training_groups",type_="check")
    op.create_check_constraint("valid_capacity","training_groups","capacity BETWEEN 1 AND 33")
    op.alter_column("training_groups","capacity",server_default="33")
