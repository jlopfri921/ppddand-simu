from alembic import op
import sqlalchemy as sa

revision = "0040"
down_revision = "0039"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("participants",sa.Column("resume_remaining_seconds",sa.Integer))
    op.create_check_constraint("resume_clock_consistency","participants",
        "resume_remaining_seconds IS NULL OR (resume_remaining_seconds > 0 AND paused_at IS NULL AND submitted_at IS NULL AND started_at IS NOT NULL)")
    op.add_column("attempt_interruptions",sa.Column("reconnected_at",sa.DateTime(timezone=True)))
    op.create_table("server_continuity",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("last_tick_at",sa.DateTime(timezone=True),nullable=False),
        sa.CheckConstraint("id = 1",name="server_continuity_singleton"))
    op.create_table("server_outages",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("last_tick_at",sa.DateTime(timezone=True),nullable=False),
        sa.Column("detected_at",sa.DateTime(timezone=True),nullable=False),
        sa.CheckConstraint("detected_at > last_tick_at",name="server_outage_interval"))
    op.create_table("server_outage_candidates",
        sa.Column("outage_id",sa.Integer,sa.ForeignKey("server_outages.id"),primary_key=True),
        sa.Column("convocation_id",sa.Integer,primary_key=True),
        sa.Column("position",sa.Integer,primary_key=True),
        sa.Column("previous_deadline",sa.DateTime(timezone=True),nullable=False),
        sa.Column("last_seen_at",sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(["convocation_id","position"],["participants.convocation_id","participants.position"],ondelete="RESTRICT"))

def downgrade():
    op.drop_table("server_outage_candidates")
    op.drop_table("server_outages")
    op.drop_table("server_continuity")
    op.drop_column("attempt_interruptions","reconnected_at")
    op.drop_constraint("resume_clock_consistency","participants",type_="check")
    op.drop_column("participants","resume_remaining_seconds")
