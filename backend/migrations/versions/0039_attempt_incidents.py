from alembic import op
import sqlalchemy as sa

revision = "0039"
down_revision = "0038"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("convocations",sa.Column("individual_start",sa.Boolean,nullable=False,server_default=sa.false()))
    op.add_column("convocations",sa.Column("admission_closed_at",sa.DateTime(timezone=True)))
    op.add_column("participants",sa.Column("paused_at",sa.DateTime(timezone=True)))
    op.add_column("participants",sa.Column("paused_remaining_seconds",sa.Integer))
    op.create_check_constraint("participant_pause_consistency","participants",
        "(paused_at IS NULL AND paused_remaining_seconds IS NULL) OR "
        "(paused_at IS NOT NULL AND paused_remaining_seconds IS NOT NULL AND paused_remaining_seconds > 0)")
    op.create_table("attempt_interruptions",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("convocation_id",sa.Integer,nullable=False),
        sa.Column("position",sa.Integer,nullable=False),
        sa.Column("paused_by",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("resumed_by",sa.Integer,sa.ForeignKey("teachers.id")),
        sa.Column("reason",sa.String(30),nullable=False),
        sa.Column("last_seen_at",sa.DateTime(timezone=True)),
        sa.Column("last_answer_at",sa.DateTime(timezone=True)),
        sa.Column("previous_deadline",sa.DateTime(timezone=True),nullable=False),
        sa.Column("paused_at",sa.DateTime(timezone=True),nullable=False),
        sa.Column("remaining_seconds",sa.Integer,nullable=False),
        sa.Column("resumed_at",sa.DateTime(timezone=True)),
        sa.Column("compensated_seconds",sa.Integer,nullable=False,server_default="0"),
        sa.Column("new_deadline",sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(["convocation_id","position"],["participants.convocation_id","participants.position"],ondelete="RESTRICT"),
        sa.CheckConstraint("remaining_seconds > 0 AND compensated_seconds >= 0",name="interruptions_time_valid"))
    op.create_index("one_active_interruption","attempt_interruptions",["convocation_id","position"],unique=True,postgresql_where=sa.text("resumed_at IS NULL"))
    # Existing convocations retain their original semantics. New ones start on login.
    op.alter_column("convocations","individual_start",server_default=sa.true())

def downgrade():
    op.drop_table("attempt_interruptions")
    op.drop_constraint("participant_pause_consistency","participants",type_="check")
    op.drop_column("participants","paused_remaining_seconds")
    op.drop_column("participants","paused_at")
    op.drop_column("convocations","admission_closed_at")
    op.drop_column("convocations","individual_start")
