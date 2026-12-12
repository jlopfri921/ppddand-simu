from alembic import op

revision = "0054"
down_revision = "0053"
branch_labels = None
depends_on = None

NAME = "ai_proposal_review_consistency"
TABLE = "ai_correction_proposals"
PREVIOUS = """(state = 'pending' AND reviewed_by IS NULL AND reviewed_at IS NULL AND reviewed_levels IS NULL AND result_revision IS NULL)
 OR (state = 'rejected' AND reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL AND reviewed_levels IS NULL AND result_revision IS NULL)
 OR (state IN ('accepted','modified') AND reviewed_by IS NOT NULL AND reviewed_at IS NOT NULL AND reviewed_levels IS NOT NULL AND result_revision = source_revision + 1)"""
STRICT = PREVIOUS.replace("AND result_revision = source_revision + 1", "AND result_revision IS NOT NULL AND result_revision = source_revision + 1")

def upgrade():
    # Validate existing rows, failing transactionally rather than silently repairing grades.
    op.drop_constraint(NAME, TABLE, type_="check")
    op.create_check_constraint(NAME, TABLE, STRICT)

def downgrade():
    op.drop_constraint(NAME, TABLE, type_="check")
    op.create_check_constraint(NAME, TABLE, PREVIOUS)
