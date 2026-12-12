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
assert parse_number("-0,25")==Decimal("-0.25")
for invalid in ("NaN","Infinity","1e3","1/2","1.000,25","abc"):
    try:parse_number(invalid)
    except ValueError:pass
    else:raise AssertionError(invalid)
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
print("Statistical aggregation and complementary suppression passed",flush=True)
