from alembic import op
revision="0022"
down_revision="0021"
branch_labels=None
depends_on=None
def upgrade():
    op.drop_constraint("media_type_allowlist","bank_media",type_="check")
    op.create_check_constraint("media_type_allowlist","bank_media","mime_type IN ('image/png','image/jpeg','audio/wav','audio/mpeg','audio/ogg')")
def downgrade():
    op.drop_constraint("media_type_allowlist","bank_media",type_="check")
    op.create_check_constraint("media_type_allowlist","bank_media","mime_type IN ('image/png','image/jpeg','audio/wav')")
