from decimal import Decimal
import json
from correction import score_item
from numeric_answers import parse_number

def check(kind,expected,choice=None,text=None,choices=None,**data):
    result=score_item({"type":kind,"points":4,**data},choice,text,choices)
    assert result==(expected[0],None if expected[1] is None else Decimal(str(expected[1])),Decimal(4)),(kind,result,expected)

for kind in ("single_choice","true_false","hotspot"):
    check(kind,("correct",4),choice=1,correct_index=1)
    check(kind,("incorrect",0),choice=0,correct_index=1)
    check(kind,("omitted",0),correct_index=1)
for kind in ("open_text","short_text"):
    check(kind,("pending",None),text="Respuesta")
    check(kind,("omitted",0),text=" ")
check("multiple_choice",("correct",4),choices=[2,0],correct_indices=[0,2])
check("multiple_choice",("partial",2),choices=[0],correct_indices=[0,2],scoring="partial")
check("multiple_choice",("incorrect",0),choices=[0,1],correct_indices=[0,2],scoring="partial")
check("multiple_choice",("incorrect",0),choices=[0],correct_indices=[0,2],scoring="exact")
for kind in ("matching","ordering"):
    check(kind,("correct",4),choices=[1,0],correct_indices=[1,0])
    check(kind,("partial",2),choices=[1,-1],correct_indices=[1,0],scoring="partial")
    check(kind,("omitted",0),choices=[-1,-1],correct_indices=[1,0])
check("cloze",("correct",4),text=json.dumps([" ÉCOLE ","went"]),gaps=[["école"],["went","travelled"]])
check("cloze",("partial",2),text=json.dumps(["ecole","went"]),gaps=[["école"],["went"]],scoring="partial")
check("cloze",("incorrect",0),text=json.dumps(["PARIS"]),gaps=[["Paris"]],case_sensitive=True)
check("numeric",("correct",4),text="78,64",numeric_value="78.54",numeric_tolerance="0.1")
check("numeric",("incorrect",0),text="78.6401",numeric_value="78.54",numeric_tolerance="0.1")
check("numeric",("omitted",0),numeric_value="0")
cells=[[{"text":"Fixed","answers":[],"numeric_value":None,"tolerance":"0"},{"text":"","answers":["Paris"],"numeric_value":None,"tolerance":"0"},{"text":"","answers":[],"numeric_value":"2.5","tolerance":"0.1"}]]
check("table_fill",("correct",4),text=json.dumps(["paris","2,6"]),table_rows=cells)
check("table_fill",("partial",2),text=json.dumps(["paris","3"]),table_rows=cells,scoring="partial")
check("table_fill",("omitted",0),table_rows=cells)
# Blank serialized responses must not be classified as incorrect.
for kind,config in (("cloze",{"gaps":[["Paris"],["2.5"]]}),("table_fill",{"table_rows":cells})):
    for empty in ([],["",""],["  ","\t"]):
        check(kind,("omitted",0),text=json.dumps(empty),**config)
    check(kind,("partial",2),text=json.dumps(["Paris",""]),scoring="partial",**config)
    check(kind,("incorrect",0),text=json.dumps(["Paris",""]),scoring="exact",**config)
check("numeric",("correct",4),text="-0,25",numeric_value="-0.25",numeric_tolerance="0")
check("numeric",("correct",4),text="0",numeric_value="0",numeric_tolerance="0")
check("numeric",("incorrect",0),text="NaN",numeric_value="0",numeric_tolerance="0")
check("multiple_choice",("omitted",0),choices=[],correct_indices=[0,2],scoring="partial")
assert parse_number("-0,25")==Decimal("-0.25")
for invalid in ("NaN","Infinity","1e3","1/2","1.000,25","abc"):
    try:parse_number(invalid)
    except ValueError:pass
    else:raise AssertionError(invalid)
# Quantization boundary regression: exercise the scoring function directly
# with synthetic tiny maxima, independently of authoring input restrictions.
from correction import correction_integrity
for kind, kwargs in [
    ("multiple_choice",{"choices":[0],"correct_indices":[0,1]}),
    ("matching",{"choices":[0,-1],"correct_indices":[0,1]}),
    ("ordering",{"choices":[0,-1],"correct_indices":[0,1]}),
    ("cloze",{"text":json.dumps(["Paris",""]),"gaps":[["Paris"],["Rome"]]}),
    ("table_fill",{"text":json.dumps(["Paris",""]),"table_rows":cells}),
]:
    answer={k:v for k,v in kwargs.items() if k in ("choices","text")}
    definition={k:v for k,v in kwargs.items() if k not in answer}
    for maximum,expected in [("0.0001",("correct",Decimal("0.0001"))),("0.0002",("partial",Decimal("0.0001")))]:
        status,score,max_score=score_item({"type":kind,"points":maximum,"scoring":"partial",**definition},None,**answer)
        assert (status,score)==expected,(kind,maximum,status,score)
        snapshot={"participants":[{"position":1,"items":[{"question_id":"synthetic","score":score,"max_score":max_score,"status":status}],"grouped_items":[]}]}
        assert correction_integrity(snapshot)["inconsistency_count"]==0
# Integrity must distinguish omitted, pending and zero-point evaluated answers.
for status,score,valid in [("omitted",0,True),("incorrect",0,True),("pending",None,True),("partial",0,False),("partial",4,False),("correct",4,True),("pending",0,False),("incorrect",None,False)]:
    sample={"participants":[{"position":1,"items":[{"question_id":"synthetic","score":score,"max_score":4,"status":status}],"grouped_items":[]}]}
    assert (correction_integrity(sample)["inconsistency_count"]==0)==valid
print("Question scoring and numeric parsing checks passed")

# Explicit rules must differ from the legacy proportional formula.
from bank import Question
from pydantic import ValidationError
rules=[{"indices":[0,2],"points":"4"},{"indices":[0],"points":"1.25"},{"indices":[2],"points":"0.50"}]
for selected,status,points in [([2,0],"correct",4),([0],"partial",1.25),([2],"partial",0.5),([0,1],"incorrect",0),([0,1,2],"incorrect",0),([],"omitted",0)]:
    check("multiple_choice",(status,points),choices=selected,correct_indices=[0,2],selection_score_rules=rules)
base={"title":"Synthetic rules","prompt":"Select","type":"multiple_choice","options":["A","B","C","D"],"correct_indices":[0,2],"points":"4","selection_score_rules":rules}
q=Question.model_validate(base)
assert Question.model_validate(q.model_dump(mode="json")).selection_score_rules==q.selection_score_rules
for changes in [
    {"selection_score_rules":[]},
    {"selection_score_rules":rules[1:]},
    {"selection_score_rules":rules+[{"indices":[2,0],"points":"1"}]},
    {"selection_score_rules":rules+[{"indices":[8],"points":"1"}]},
    {"selection_score_rules":rules+[{"indices":[1,1],"points":"1"}]},
    {"selection_score_rules":rules+[{"indices":[1],"points":"-1"}]},
    {"selection_score_rules":rules+[{"indices":[1],"points":"5"}]},
    {"selection_score_rules":rules+[{"indices":[1],"points":"4"}]},
    {"scoring":"partial"},
    {"points":"3"},
]:
    try:Question.model_validate({**base,**changes})
    except ValidationError:pass
    else:raise AssertionError(changes)
from exams import UnitInput
unit={"title":"Synthetic group","question_version_ids":[1,2,3],"grouped_rubrics":[{"title":"Written block","question_version_ids":[1,2],"rubric_version_id":1}]}
assert UnitInput.model_validate(unit).grouped_rubrics[0].question_version_ids==[1,2]
for changes in [
    {"grouped_rubrics":[{"title":"Invalid","question_version_ids":[1,4],"rubric_version_id":1}]},
    {"grouped_rubrics":[{"title":"Invalid","question_version_ids":[1,1],"rubric_version_id":1}]},
    {"grouped_rubrics":unit["grouped_rubrics"]+[{"title":"Overlap","question_version_ids":[2,3],"rubric_version_id":1}]},
    {"points_override":{1:"2"}},
]:
    try:UnitInput.model_validate({**unit,**changes})
    except ValidationError:pass
    else:raise AssertionError(changes)
print("Explicit selection scoring and grouped rubric input validation passed")


# Synthetic short-answer policies; not official answer keys.
from bank import ShortTextPolicy
strict={"accepted_answers":["école","collège"]}
for answer,status,points in [
    ("école","correct",4),("  collège  ","correct",4),
    ("e\u0301cole","correct",4),("École","incorrect",0),
    ("ecole","incorrect",0),("école.","incorrect",0),
    (" ","omitted",0),(None,"omitted",0),
]:
    check("short_text",(status,points),text=answer,short_text_policy=strict)
for policy,answer,status,points in [
    ({**strict,"case_sensitive":False},"ÉCOLE","correct",4),
    ({**strict,"case_sensitive":False},"ECOLE","incorrect",0),
    ({**strict,"ignore_accents":True},"ecole","correct",4),
    ({**strict,"ignore_accents":True},"ECOLE","incorrect",0),
    ({**strict,"ignore_accents":True,"case_sensitive":False},"ECOLE","correct",4),
    ({**strict,"ignore_accents":True,"case_sensitive":False},"lycée","incorrect",0),
]:
    check("short_text",(status,points),text=answer,short_text_policy=policy)
short={"title":"Synthetic short answer","prompt":"Write one word","type":"short_text","points":"4","short_text_policy":strict}
q=Question.model_validate(short)
assert Question.model_validate(q.model_dump(mode="json")).short_text_policy==q.short_text_policy
assert q.rubric_version_id is None
for policy in [
    {"accepted_answers":[]},{"accepted_answers":[""]},{"accepted_answers":["  "]},
    {"accepted_answers":["a"*201]},{"accepted_answers":[str(i) for i in range(21)]},
    {"accepted_answers":["école","e\u0301cole"]},
    {"accepted_answers":["Paris","PARIS"],"case_sensitive":False},
    {"accepted_answers":["école","ecole"],"ignore_accents":True},
    {"accepted_answers":["\u0301"],"ignore_accents":True},
]:
    try:ShortTextPolicy.model_validate(policy)
    except ValidationError:pass
    else:raise AssertionError(policy)
for changes in [
    {"rubric_version_id":1},{"type":"open_text"},
    {"type":"single_choice","options":["A","B"],"correct_index":0},
    {"short_text_policy":None},
]:
    try:Question.model_validate({**short,**changes})
    except ValidationError:pass
    else:raise AssertionError(changes)
assert Question.model_validate({**short,"short_text_policy":None,"rubric_version_id":1}).rubric_version_id==1
print("Short-answer scoring, normalization, policy validation and roundtrip passed")


# Statistical aggregation: equal participant weighting, explicit denominators and suppression.
from correction import aggregate_snapshot
def participant(score=3,maximum=4,submitted=True,complete=True,blocked=False,weighted=None):
    return {"submitted":submitted,"evaluation_complete":complete,"global_score_blocked":blocked,
            "score":score,"max_score":maximum,"weighted_score":weighted,"position":999}
def aggregate(rows,weighted=False):
    return aggregate_snapshot({"participants":rows,"weighted":weighted,"corrected":True,"result_scale":100})
a=aggregate([participant() for _ in range(5)])
assert a["mean_percent"]==75 and a["registered"]==a["global_score_eligible"]==5
assert a["reference_kind"]=="simulator" and "participants" not in a and "position" not in a
assert aggregate([participant(1,2)]*5+[participant(9,10)]*5)["mean_percent"]==70
assert aggregate([participant(weighted=25)]*5+[participant(weighted=75)]*5,True)["mean_percent"]==50
for rows in ([],[participant()]*4,[participant()]*5+[participant(submitted=False,complete=False)],
             [participant()]*5+[participant(complete=False)],
             [participant()]*5+[participant(blocked=True)]):
    a=aggregate(rows)
    assert a["suppressed"] and all(a[k] is None for k in ("registered","submitted","evaluation_complete","global_score_eligible","mean_percent"))
a=aggregate([participant()]*5+[participant(submitted=False,complete=False)]*5+[participant(complete=False)]*5+[participant(blocked=True)]*5)
assert not a["suppressed"] and (a["registered"],a["submitted"],a["evaluation_complete"],a["global_score_eligible"])==(20,15,10,5)
assert a["mean_percent"]==75
a=aggregate([participant(blocked=True)]*5)
assert not a["suppressed"] and a["global_score_eligible"]==0 and a["mean_percent"] is None
a=aggregate([participant(0,4)]*5)
assert a["mean_percent"]==0
# Distribution, median and population dispersion (synthetic cohorts).
a=aggregate([participant(1,4)]*5+[participant(3,4)]*5)
assert a["mean_percent"]==50 and a["median_percent"]==50 and a["population_sd_percent"]==25
assert a["participation_percent"]==100 and a["completion_percent"]==100
assert not a["distribution_suppressed"] and [b["count"] for b in a["distribution"]]==[0,5,0,5]
a=aggregate([participant(1,4)]*5+[participant(3,4)]*4+[participant(2,4)])
assert a["distribution_suppressed"] and all(b["count"] is None for b in a["distribution"])
assert a["median_percent"] is None and a["population_sd_percent"] is None
a=aggregate([participant(0,4)]*5)
assert a["mean_percent"]==0 and a["median_percent"] is None
a=aggregate([participant(3,4)]*5+[participant(submitted=False,complete=False)]*5)
assert a["participation_percent"]==50 and a["completion_percent"]==100
a=aggregate([participant()]*5+[participant(complete=False)]*5)
assert a["completion_percent"]==50
a=aggregate([participant()]*4)
assert a["participation_percent"] is None and a["completion_percent"] is None
assert a["distribution_suppressed"] and all(b["count"] is None for b in a["distribution"])

# Item and unit analysis: grouped members excluded, pending distinct from omitted.
from correction import item_analysis_snapshot
model={"questions":[{"id":"q1","prompt":"Pregunta sintética","unit_id":"u1"},{"id":"q2","prompt":"Miembro agrupado","unit_id":"u1"}],
       "units":[{"id":"u1","title":"Unidad sintética","grouped_rubrics":[{"id":"g1","title":"Rúbrica sintética","question_ids":["q2"]}]}]}
def analysis_participant(status,score,submitted=True):
    p=participant(score=score,maximum=4,submitted=submitted,complete=score is not None)
    p.update(items=[{"question_id":"q1","status":status,"score":score,"max_score":2}],
             grouped_items=[{"group_id":"g1","status":"correct","score":2,"max_score":2}],
             unit_results=[{"id":"u1","score":None if score is None else score+2,"max_score":4}])
    return p
def item_summary(rows):
    return item_analysis_snapshot({"participants":rows,"weighted":False,"corrected":True,"result_scale":100},model)
result=item_summary([analysis_participant("correct",2)]*5+[analysis_participant("omitted",0)]*5)
assert [i["id"] for i in result["items"]]==["q1","g1"]
assert result["items"][0]["counts"]=={"correct":5,"partial":0,"incorrect":0,"omitted":5}
assert result["items"][0]["mean_percent"]==50 and result["units"][0]["mean_percent"]==75
assert result["items"][1]["mean_percent"]==100
result=item_summary([analysis_participant("correct",2)]*5+[analysis_participant("pending",None)]*5)
assert result["items"][0]["eligible"]==5 and result["items"][0]["counts"]["omitted"]==0
result=item_summary([analysis_participant("correct",2)]*9+[analysis_participant("omitted",0)])
assert all(i["suppressed"] and i["mean_percent"] is None and i["eligible"] is None for i in result["items"]+result["units"])
assert all(v is None for i in result["items"] for v in i["counts"].values())
assert "participants" not in result
print("Extended descriptive analysis and item privacy checks passed",flush=True)
print("Statistical aggregation and complementary suppression passed",flush=True)


# Report exports: synthetic data only, no database or real students.
from copy import deepcopy
from io import BytesIO
from zipfile import ZipFile
from xml.etree import ElementTree as ET
from unittest.mock import patch
from fastapi import HTTPException, Response
from correction import report_docx, report_pdf, export_report_docx, export_report_pdf
indicator={"dimension":"specific_competencies","profile":"ESO","mapping_basis":"documented",
           "label":"Comprensión & expresión <texto>","item_count":2,"eligible":10,"mean_percent":75.5,
           "suppressed":False,"evidence_token":"private-token-sentinel"}
draft={"id":7,"revision":3,"content":{"report":{
    "recipient":"etcp","recipient_detail":None,"purpose":"Evaluación & revisión <interna>",
    "scope":{"subject":"Lengua","group":"2º ESO","scheduled_at":"2026-12-01","convocation_id":5,"exam_version_id":2},
    "generated_at":"2026-12-12","statistics":{"suppressed":False,"registered":10,"submitted":10,
    "evaluation_complete":10,"global_score_eligible":10,"mean_percent":75.5},
    "competencies":{"indicators":[indicator]},"methodology":"Metodología descriptiva",
    "limitations":["Resultados no oficiales."]},
    "actions":[{"evidence":indicator,"need":"Lectura comprensiva","action":"Reforzar comprensión",
    "responsible":"Departamento","deadline":"2027-01-30","indicator":"Seguimiento","target":"80 %",
    "review":"Primera revisión\nSegunda revisión"}]}}
ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
def word_text(data):
    with ZipFile(BytesIO(data)) as archive:
        assert archive.testzip() is None
        assert {"[Content_Types].xml","_rels/.rels","word/document.xml","word/styles.xml","word/footer1.xml","word/_rels/document.xml.rels"}<=set(archive.namelist())
        for name in archive.namelist():
            ET.fromstring(archive.read(name))
        body=ET.fromstring(archive.read("word/document.xml"))
        footer=ET.fromstring(archive.read("word/footer1.xml"))
        assert body.find(".//w:br",ns) is not None
        assert "NO OFICIAL" in "".join(footer.itertext())
        return "\n".join(t.text or "" for t in body.findall(".//w:t",ns))
text=word_text(report_docx(draft))
for expected in ("Evaluación & revisión <interna>","Comprensión & expresión <texto>","75,5","Documentada","01/12/2026","Reforzar comprensión","2027-01-30","Segunda revisión","ETCP","BORRADOR"):
    assert expected in text,expected
assert "private-token-sentinel" not in text
assert report_pdf(draft).startswith(b"%PDF-")
hidden=deepcopy(draft)
hidden["content"]["report"]["statistics"].update(suppressed=True,registered=987654,mean_percent=987654)
hidden_indicator=hidden["content"]["report"]["competencies"]["indicators"][0]
hidden_indicator.update(suppressed=True,eligible=987654,mean_percent=987654)
hidden["content"]["actions"][0]["evidence"]=hidden_indicator
hidden_text=word_text(report_docx(hidden))
assert "987654" not in hidden_text and "Datos suprimidos por privacidad." in hidden_text
for endpoint,extension,mime in ((export_report_docx,"docx","application/vnd.openxmlformats-officedocument.wordprocessingml.document"),(export_report_pdf,"pdf","application/pdf")):
    with patch("correction.report_draft_detail",return_value=draft) as lookup, patch("correction.psycopg.connect") as audit_db:
        response=endpoint(7,Response(),3,{"id":42})
        assert lookup.call_args.args[2]=={"id":42}
        audit_execute=audit_db.return_value.__enter__.return_value.execute
        audit_execute.assert_called_once_with("INSERT INTO security_audit(event) VALUES (%s)",(f"report_draft_exported:{extension}:7:revision:3:teacher:42",))
        assert response.media_type==mime and response.headers["cache-control"]=="no-store"
        assert response.headers["content-disposition"]=='attachment; filename="informe-7-r3-borrador.'+extension+'"'
        try:endpoint(7,Response(),2,{"id":42})
        except HTTPException as error:assert error.status_code==409
        else:raise AssertionError("Stale revision accepted")
        assert audit_execute.call_count==1
    with patch("correction.report_draft_detail",side_effect=HTTPException(404,"Borrador no disponible")):
        try:endpoint(7,Response(),3,{"id":99})
        except HTTPException as error:assert error.status_code==404
        else:raise AssertionError("Unavailable draft exported")
print("Report document structure, suppression and endpoint revision checks passed",flush=True)

# Regression checks for editable Word presentation and the shared document content.
from correction import render_report_content
with ZipFile(BytesIO(report_docx(draft))) as archive:
    root=ET.fromstring(archive.read("word/styles.xml"))
    footer=ET.fromstring(archive.read("word/footer1.xml"))
    document=ET.fromstring(archive.read("word/document.xml"))
    w="{"+ns["w"]+"}"
    styles={s.attrib[w+"styleId"]:s for s in root.findall("w:style",ns)}
    assert styles["Normal"].attrib[w+"default"]=="1"
    for name in ("Title","Heading2","Heading3"):
        assert styles[name].find("w:basedOn",ns).attrib[w+"val"]=="Normal"
        assert styles[name].find("w:pPr/w:keepNext",ns) is not None
    assert styles["BodyText"].find("w:rPr/w:lang",ns).attrib[w+"val"]=="es-ES"
    assert footer.find(".//w:fldSimple",ns).attrib[w+"instr"]=="PAGE"
    page_size=document.find(".//w:pgSz",ns)
    assert (page_size.attrib[w+"w"],page_size.attrib[w+"h"])==("11906","16838")
    assert document.find(".//w:footerReference",ns) is not None
    assert not any(name.startswith("word/media/") for name in archive.namelist())
def capture_report(item):
    lines=[]
    render_report_content(item,lambda value,style="BodyText":lines.append(str(value)),lambda value:lines.append(str(value)),lambda label,value:lines.append(f"{label}: {value if value is not None else 'No calculable'}"))
    return lines
expected_lines=capture_report(draft)
actual_word=word_text(report_docx(draft))
# Field labels and values now occupy adjacent native Word table cells.
with ZipFile(BytesIO(report_docx(draft))) as archive:
    document=ET.fromstring(archive.read("word/document.xml"))
    header=ET.fromstring(archive.read("word/header1.xml"))
    assert document.find(".//w:headerReference",ns) is not None
    assert "Centro educativo" in "".join(header.itertext())
    pairs=[]
    for row in document.findall(".//w:tr",ns):
        cells=row.findall("w:tc",ns)
        if len(cells)==2:
            pairs.append(": ".join("\n".join(t.text or "" for t in cell.findall(".//w:t",ns)) for cell in cells))
    comparable=actual_word+"\n"+"\n".join(pairs)
    for expected in expected_lines:
        assert expected in comparable,expected

assert "987654" not in "\n".join(capture_report(hidden))
assert "private-token-sentinel" not in "\n".join(expected_lines)
print("Word presentation and shared report content regression checks passed",flush=True)

# Expanded report options, charts and action schedule validation.
from correction import ReportRequest, ImprovementActionInput, report_chart_series
from pydantic import ValidationError
expanded=deepcopy(draft)
rep=expanded["content"]["report"]
rep["scope"].update(center_name="Centro CI & pruebas",academic_start_year=2026,grade_code="eso_2")
rep["sections"]={"statistics":True,"competencies":True,"item_analysis":False,"improvement_plan":False,"charts":True}
rep["statistics"].update(distribution_suppressed=False,distribution=[{"label":"0–<25","count":0},{"label":"75–100","count":10}],median_percent=75,population_sd_percent=0,participation_percent=100,completion_percent=100)
assert len(report_chart_series(rep))==2
rendered="\n".join(capture_report(expanded))
assert "2026-2027" in rendered and "Mediana (%)" in rendered
assert "Reforzar comprensión" not in rendered
with ZipFile(BytesIO(report_docx(expanded))) as archive:
    root=ET.fromstring(archive.read("word/document.xml"))
    assert root.findall(".//w:tbl",ns)
    assert "Centro CI & pruebas" in "".join(ET.fromstring(archive.read("word/header1.xml")).itertext())
assert report_pdf(expanded).startswith(b"%PDF-")
rep["statistics"]["distribution_suppressed"]=True
assert all(title!="Distribución de puntuaciones" for title,*_ in report_chart_series(rep))
rep["statistics"]["suppressed"]=True
assert report_chart_series(rep)==[]
for values in ({"deadline":"2027-02-30"},{"start_date":"2027-03-01","deadline":"2027-02-01"},{"start_date":"2027-03-01","review_date":"2027-02-01"}):
    try:ImprovementActionInput(**values)
    except ValidationError:pass
    else:raise AssertionError("Invalid improvement schedule accepted")
assert ImprovementActionInput(start_date="2027-01-01",deadline="2027-02-01",review_date="2027-03-01").followup_status=="not_started"
print("Expanded report configuration, chart privacy and action schedules passed",flush=True)


# Portable exam serialization: old contracts, scoring, timing, media and ZIP round trips.
from exams import PortableExam, encode_portable_zip, decode_portable_zip, exam_template_rows, convert_exam_tables, EXCEL_COLUMNS
from fastapi import HTTPException
import base64, hashlib, io, wave
from PIL import Image
tables={name:[dict(zip(EXCEL_COLUMNS[name],row)) for row in rows] for name,rows in exam_template_rows("MAT","CI-ROUNDTRIP").items()}
legacy=convert_exam_tables(tables)
assert legacy.show_timer and legacy.show_progress and legacy.warning_minutes is None
doc=legacy.model_dump(mode="json")
doc.update(grade_code="eso_2",show_timer=False,show_progress=False,warning_minutes=[7,2])
doc["units"][0]["points_override"]={"0":"2.50"}
image_buffer=io.BytesIO()
Image.new("RGB",(32,32),"white").save(image_buffer,format="PNG")
image=image_buffer.getvalue()
doc["unit_images"]={"ui1":{"title":"Imagen sintética","description":"Cuadro blanco","source_note":"Original sintético CI","mime_type":"image/png","sha256":hashlib.sha256(image).hexdigest(),"data_base64":base64.b64encode(image).decode("ascii")}}
doc["units"][0]["image_keys"]=["ui1"]
audio_buffer=io.BytesIO()
with wave.open(audio_buffer,"wb") as w:
    w.setnchannels(1);w.setsampwidth(2);w.setframerate(16000);w.writeframes(b"\x00\x00"*16000)
audio=audio_buffer.getvalue()
doc["audio"]=[{"title":"Audio sintético","description":"Silencio de prueba","transcript":"Silencio","source_note":"Original sintético CI","mime_type":"audio/wav","sha256":hashlib.sha256(audio).hexdigest(),"data_base64":base64.b64encode(audio).decode("ascii")}]
doc["units"][0]["listening"]={"mode":"collective","repetitions":2,"reading_seconds":45,"pause_seconds":15,"audio_positions":[0]}
portable=PortableExam.model_validate(doc)
assert PortableExam.model_validate_json(portable.model_dump_json())==portable
zipped=encode_portable_zip(portable)
assert decode_portable_zip(zipped)==portable
with ZipFile(BytesIO(zipped)) as z:
    assert set(z.namelist())=={"exam.json","media/resource-1.png","media/resource-2.wav"}
    assert "data_base64" not in z.read("exam.json").decode()
for mutate in (lambda d:d["units"][0].update(image_keys=["missing"]),lambda d:d["units"][0].update(points_override={"99":"2"}),lambda d:d.update(warning_minutes=[15]),lambda d:d["units"][0]["listening"].update(audio_positions=[2])):
    bad=deepcopy(doc);mutate(bad)
    try:PortableExam.model_validate(bad)
    except ValidationError:pass
    else:raise AssertionError("Invalid portable references or timing accepted")
bad=deepcopy(doc);bad["unit_images"]["ui1"]["sha256"]="0"*64
try:encode_portable_zip(PortableExam.model_validate(bad))
except HTTPException as e:assert e.status_code==422
else:raise AssertionError("Corrupt image exported")
print("Portable JSON/ZIP round trip and rejection checks passed",flush=True)

from correction import report_timestamp,report_basis
assert report_timestamp("2026-07-01T22:30:00+00:00")=="02/07/2026 · 00:30 (Madrid)"
assert report_timestamp("2026-12-01T09:00:00+00:00")=="01/12/2026 · 10:00 (Madrid)"
assert report_timestamp("2026-12-01")=="01/12/2026"
assert report_basis("teacher_estimate")=="Estimación docente"
assert report_basis("rubric")=="Rúbrica independiente"
assert "documented" not in text
print("Report dates, Spanish number formatting and curriculum labels passed")
