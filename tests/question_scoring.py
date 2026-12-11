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
