from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
import json
revision="0008"
down_revision="0007"
branch_labels=None
depends_on=None

def upgrade():
    op.create_table("exam_models",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("subject_id",sa.Integer,sa.ForeignKey("subjects.id"),nullable=False),
        sa.Column("code",sa.String(60),nullable=False,unique=True),
        sa.Column("title",sa.String(160),nullable=False))
    op.create_table("exam_versions",
        sa.Column("id",sa.Integer,primary_key=True),
        sa.Column("model_id",sa.Integer,sa.ForeignKey("exam_models.id"),nullable=False),
        sa.Column("version",sa.Integer,nullable=False),
        sa.Column("content",postgresql.JSONB,nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),server_default=sa.func.now(),nullable=False),
        sa.UniqueConstraint("model_id","version",name="unique_exam_version"),
        sa.CheckConstraint("version>0",name="positive_exam_version"))
    op.add_column("convocations",sa.Column("exam_version_id",sa.Integer,sa.ForeignKey("exam_versions.id"),nullable=True))
    conn=op.get_bind()
    examples=[
        ("LEN","Lectura: el huerto escolar","El alumnado plantó tomates en marzo. Para ahorrar agua instaló un sistema de riego por goteo. En junio recogió la primera cosecha.",
         [("¿Cuándo se plantaron los tomates?",["Marzo","Junio","Enero"],0),("¿Para qué se instaló el riego por goteo?",["Aumentar el ruido","Ahorrar agua","Cambiar el suelo"],1)]),
        ("MAT","Una excursión","Un grupo de 28 estudiantes visita un museo. El autobús cuesta 140 euros y la entrada cuesta 4 euros por estudiante.",
         [("¿Cuánto cuesta el autobús por estudiante?",["4 euros","5 euros","7 euros"],1),("¿Cuál es el coste total?",["252 euros","168 euros","112 euros"],0)]),
        ("ENG","Reading: the school club","Mia goes to the photography club on Wednesdays. The club starts at four and finishes at five. This week she will take pictures of trees in the school garden.",
         [("When does Mia go to the club?",["Monday","Wednesday","Friday"],1),("What will she photograph?",["Trees","Cars","Books"],0)]),
        ("FRA","Lecture : au collège","Le mercredi, Lina va au club de musique à quinze heures. Elle joue de la guitare avec son ami Paul. Le club se termine à seize heures.",
         [("Quel jour Lina va-t-elle au club ?",["Lundi","Mercredi","Vendredi"],1),("De quel instrument joue Lina ?",["Du piano","De la guitare","Du violon"],1)])
    ]
    for code,title,stimulus,questions in examples:
        subject=conn.execute(sa.text("SELECT id FROM subjects WHERE code=:code"),{"code":code}).scalar_one()
        mid=conn.execute(sa.text("INSERT INTO exam_models(subject_id,code,title) VALUES (:s,:c,:t) RETURNING id"),{"s":subject,"c":code+"-DEMO-01","t":title}).scalar_one()
        content={"schema_version":1,"provenance":"original_demo","review_status":"technical_only","stimulus":{"type":"text","text":stimulus},"questions":[{"id":f"q{i}","type":"single_choice","prompt":q,"options":opts,"correct_index":answer,"points":1} for i,(q,opts,answer) in enumerate(questions,1)]}
        conn.execute(sa.text("INSERT INTO exam_versions(model_id,version,content) VALUES (:m,1,CAST(:c AS jsonb))"),{"m":mid,"c":json.dumps(content,ensure_ascii=False)})
def downgrade():
    op.drop_column("convocations","exam_version_id")
    op.drop_table("exam_versions")
    op.drop_table("exam_models")
