from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("institution",
        sa.Column("id", sa.Integer, primary_key=True),
        *[sa.Column(n, sa.String(s), nullable=False, server_default="") for n,s in
          [("name",200),("code",30),("locality",120),("province",120),("contact_email",254)]],
        sa.CheckConstraint("id = 1", name="single_institution"))
    op.execute("INSERT INTO institution (id) VALUES (1)")
    op.create_table("academic_years",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("start_year",sa.Integer,nullable=False,unique=True),
        sa.Column("active",sa.Boolean,nullable=False,server_default=sa.false()),
        sa.CheckConstraint("start_year BETWEEN 2000 AND 2200",name="valid_year"))
    op.create_index("single_active_year","academic_years",["active"],unique=True,postgresql_where=sa.text("active"))
    subjects=op.create_table("subjects",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("code",sa.String(24),nullable=False,unique=True),
        sa.Column("name",sa.String(120),nullable=False),
        sa.Column("language",sa.String(35)),
        sa.Column("active",sa.Boolean,nullable=False,server_default=sa.true()))
    op.bulk_insert(subjects,[{"code":c,"name":n,"language":l} for c,n,l in [
        ("LEN","Lengua Castellana y Literatura",None),("MAT","Matemáticas",None),
        ("ENG","Inglés","en"),("FRA","Francés","fr")]])
    op.create_table("training_groups",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("year_id",sa.Integer,sa.ForeignKey("academic_years.id"),nullable=False),
        sa.Column("name",sa.String(100),nullable=False),
        sa.Column("capacity",sa.Integer,nullable=False,server_default="33"),
        sa.CheckConstraint("capacity BETWEEN 1 AND 33",name="valid_capacity"),
        sa.UniqueConstraint("year_id","name",name="unique_group_year"))

def downgrade():
    for table in ("training_groups","subjects","academic_years","institution"):
        op.drop_table(table)
