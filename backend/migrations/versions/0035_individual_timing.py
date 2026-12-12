from alembic import op
import sqlalchemy as sa

revision = "0035"
down_revision = "0034"
branch_labels = None
depends_on = None

def upgrade():
    op.add_column("institution", sa.Column("ordinary_capacity", sa.Integer, nullable=False, server_default="30"))
    op.add_column("institution", sa.Column("administrative_capacity", sa.Integer, nullable=False, server_default="33"))
    op.create_check_constraint("capacity_policy_order", "institution",
                               "ordinary_capacity > 0 AND administrative_capacity >= ordinary_capacity")
    op.add_column("training_groups", sa.Column("exceptional_authorized", sa.Boolean, nullable=False, server_default=sa.false()))
    op.add_column("training_groups", sa.Column("capacity_reason", sa.String(30)))
    op.create_check_constraint("capacity_reason_valid", "training_groups",
                               "capacity_reason IS NULL OR capacity_reason IN ('administrative','force_majeure','singularity')")
    op.create_check_constraint("exceptional_reason_required", "training_groups",
                               "NOT exceptional_authorized OR (capacity_reason IS NOT NULL AND capacity_reason IN ('force_majeure','singularity'))")
    op.add_column("participants", sa.Column("custom_duration_minutes", sa.Integer))
    op.add_column("participants", sa.Column("extra_time_seconds", sa.Integer, nullable=False, server_default="0"))
    op.add_column("participants", sa.Column("effective_deadline", sa.DateTime(timezone=True)))
    op.create_check_constraint("custom_duration_valid", "participants",
                               "custom_duration_minutes IS NULL OR custom_duration_minutes BETWEEN 5 AND 240")
    op.create_check_constraint("extra_time_valid", "participants", "extra_time_seconds BETWEEN 0 AND 14400")
    op.execute("""UPDATE participants p SET effective_deadline =
        c.opened_at + c.duration_minutes * interval '1 minute'
        FROM convocations c WHERE c.id=p.convocation_id AND c.opened_at IS NOT NULL""")
    op.create_table("participant_time_changes",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("convocation_id", sa.Integer, nullable=False),
        sa.Column("position", sa.Integer, nullable=False),
        sa.Column("teacher_id", sa.Integer, sa.ForeignKey("teachers.id"), nullable=False),
        sa.Column("previous_seconds", sa.Integer, nullable=False),
        sa.Column("new_seconds", sa.Integer, nullable=False),
        sa.Column("reason", sa.String(30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["convocation_id","position"], ["participants.convocation_id","participants.position"], ondelete="RESTRICT"),
        sa.CheckConstraint("previous_seconds BETWEEN 300 AND 14400 AND new_seconds BETWEEN 300 AND 14400", name="time_change_bounds"),
        sa.CheckConstraint("reason IN ('planned','incident','authorized_adjustment')", name="time_change_reason"))
    op.create_index("participant_time_changes_lookup", "participant_time_changes", ["convocation_id","position"])

def downgrade():
    op.drop_table("participant_time_changes")
    op.drop_constraint("extra_time_valid","participants",type_="check")
    op.drop_constraint("custom_duration_valid","participants",type_="check")
    for col in ("effective_deadline","extra_time_seconds","custom_duration_minutes"):
        op.drop_column("participants",col)
    op.drop_constraint("exceptional_reason_required","training_groups",type_="check")
    op.drop_constraint("capacity_reason_valid","training_groups",type_="check")
    op.drop_column("training_groups","capacity_reason")
    op.drop_column("training_groups","exceptional_authorized")
    op.drop_constraint("capacity_policy_order","institution",type_="check")
    op.drop_column("institution","administrative_capacity")
    op.drop_column("institution","ordinary_capacity")
