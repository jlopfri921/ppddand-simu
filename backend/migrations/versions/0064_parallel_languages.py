"""One language per anonymous roster entry, parallel versions per slot."""
from alembic import op

revision="0064"
down_revision="0063"
branch_labels=None
depends_on=None

def upgrade():
    op.drop_constraint("diagnostic_unique_slot","evaluation_campaigns",type_="unique")
    op.create_unique_constraint("diagnostic_unique_subject_slot","evaluation_campaigns",
                                ["series_id","day_number","part_number","subject_id"])
    op.execute("""CREATE TABLE diagnostic_languages(
        pseudonym varchar(40) PRIMARY KEY REFERENCES diagnostic_roster(pseudonym) ON DELETE CASCADE,
        subject_id integer NOT NULL REFERENCES subjects(id))""")
    op.execute("""CREATE VIEW diagnostic_seats AS
        SELECT c.id AS convocation_id,r.position,r.pseudonym
        FROM convocations c JOIN evaluation_campaigns e ON e.id=c.campaign_id
        JOIN subjects s ON s.id=e.subject_id
        JOIN diagnostic_roster r ON r.series_id=e.series_id AND r.group_id=c.group_id
        LEFT JOIN diagnostic_languages l ON l.pseudonym=r.pseudonym
        WHERE l.subject_id IS NULL OR s.code IN ('MAT','LEN') OR l.subject_id=e.subject_id""")

def downgrade():
    op.execute("""DO $$ BEGIN IF EXISTS(SELECT 1 FROM diagnostic_languages)
        THEN RAISE EXCEPTION 'Cannot remove existing language allocations'; END IF; END $$""")
    op.execute("DROP VIEW diagnostic_seats")
    op.drop_table("diagnostic_languages")
    op.drop_constraint("diagnostic_unique_subject_slot","evaluation_campaigns",type_="unique")
    op.create_unique_constraint("diagnostic_unique_slot","evaluation_campaigns",["series_id","day_number","part_number"])
