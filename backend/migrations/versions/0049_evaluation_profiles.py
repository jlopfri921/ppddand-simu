from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0049"
down_revision = "0048"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("evaluation_profiles",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("key",sa.String(64),nullable=False,unique=True),
        sa.Column("owner_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()))
    op.create_table("evaluation_profile_versions",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("profile_id",sa.Integer,sa.ForeignKey("evaluation_profiles.id"),nullable=False),
        sa.Column("revision",sa.Integer,nullable=False),
        sa.Column("schema_version",sa.Integer,nullable=False),
        sa.Column("content",JSONB,nullable=False),
        sa.Column("created_by",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.UniqueConstraint("profile_id","revision",name="evaluation_profile_revision_unique"),
        sa.CheckConstraint("revision > 0 AND schema_version > 0",name="evaluation_profile_revision_positive"),
        sa.CheckConstraint("jsonb_typeof(content) = 'object'",name="evaluation_profile_content_object"))
    op.create_table("evaluation_profile_events",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("version_id",sa.Integer,sa.ForeignKey("evaluation_profile_versions.id"),nullable=False),
        sa.Column("status",sa.String(16),nullable=False),
        sa.Column("actor_id",sa.Integer,sa.ForeignKey("teachers.id"),nullable=False),
        sa.Column("note",sa.String(2000),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False,server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('draft','in_review','approved','archived')",name="evaluation_profile_event_status"))
    op.create_index("evaluation_profile_events_version_idx","evaluation_profile_events",["version_id","id"])
    # No backfill: existing exams retain their original JSON snapshots.

def downgrade():
    op.drop_index("evaluation_profile_events_version_idx",table_name="evaluation_profile_events")
    op.drop_table("evaluation_profile_events")
    op.drop_table("evaluation_profile_versions")
    op.drop_table("evaluation_profiles")
