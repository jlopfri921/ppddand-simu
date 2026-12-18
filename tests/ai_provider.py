"""Deterministic AI contract tests without network or external models."""
import os
from unittest.mock import patch
from fastapi import HTTPException
from pydantic import ValidationError
import ai_provider as ai

def rejects(status,call):
    try:call()
    except HTTPException as exc:assert exc.status_code==status,(exc.status_code,status)
    else:raise AssertionError("Expected HTTP rejection")

def invalid(call):
    try:call()
    except ValidationError:pass
    else:raise AssertionError("Expected validation rejection")

with patch.dict(os.environ,{"SIMU_AI_ENABLED":"false"},clear=False):
    assert ai.configuration() is None
    rejects(503,lambda:ai.generate_json("test","system","prompt",{}))

# Server configuration alone never grants inference permission.
with patch.dict(os.environ,{"SIMU_AI_ENABLED":"true","SIMU_AI_CORRECTION_ENABLED":"true","SIMU_AI_MODELS":"test"}):
    with patch.object(ai,"call_ollama") as network:
        for policy in [None,(False,False,["test"]),(True,True,["other"])]:
            with patch.object(ai,"center_policy",return_value=policy):
                assert ai.settings()==(None,False)
                rejects(503,lambda:ai.generate_json("test","system","prompt",{}))
        with patch.object(ai,"center_policy",return_value=(True,False,["test"])):
            assert ai.configuration()["models"]==["test"] and not ai.correction_enabled()
        network.assert_not_called()

with patch.object(ai,"center_policy",return_value=(True,False,["test","other"])),patch.dict(os.environ,{"SIMU_AI_ENABLED":"true","SIMU_AI_PROVIDER":"ollama","SIMU_AI_MODELS":"test,test,other","SIMU_OLLAMA_URL":"http://localhost:11434"},clear=False):
    assert ai.configuration()["models"]==["test","other"]
    rejects(422,lambda:ai.generate_json("unauthorized","system","prompt",{}))
    rejects(422,lambda:ai.generate_json("test","system","x"*25000,{}))
    with patch.object(ai,"call_ollama",return_value={"done":True,"response":'{"ok":true}'}) as provider:
        assert ai.generate_json("test","system","prompt",{"type":"object"})=={"ok":True}
        assert provider.call_args.args[1]=="/api/generate"
        assert provider.call_args.args[2]["stream"] is False
    for response in [{"done":False},{"done":True,"response":"bad"},{"done":True,"response":"[]"}]:
        with patch.object(ai,"call_ollama",return_value=response):
            rejects(502,lambda:ai.generate_json("test","system","prompt",{}))
    assert ai.slot.acquire(blocking=False)
    try:rejects(429,lambda:ai.generate_json("test","system","prompt",{}))
    finally:ai.slot.release()
    with patch.dict(os.environ,{"SIMU_OLLAMA_URL":"http://user:pass@localhost:11434"}):
        rejects(503,ai.configuration)

q={"title":"Contexto original","prompt":"¿Qué valor corresponde?","type":"single_choice","options":["Uno","Dos"],"correct_index":1}
assert ai.GeneratedQuestion.model_validate(q).correct_index==1
invalid(lambda:ai.GeneratedQuestion.model_validate({**q,"correct_index":9}))
invalid(lambda:ai.GeneratedQuestion.model_validate({**q,"stimulus_version_id":99}))
assert len(ai.GeneratedUnit.model_validate({"title":"Unidad","stimulus":"Texto común","questions":[q,{**q,"prompt":"Otra actividad"}]}).questions)==2
invalid(lambda:ai.GeneratedUnit.model_validate({"title":"Unidad","stimulus":"Texto","questions":[q]}))
rubric={"title":"Rúbrica","criteria":[{"title":"Argumentación","levels":[{"label":"Inicial","descriptor":"Sin argumento","points":"0"},{"label":"Logrado","descriptor":"Justifica su respuesta","points":"2"}]}]}
written={"title":"Actividad","prompt":"Justifica tu respuesta","reference_answer":"Una justificación posible","rubric":rubric}
assert ai.WrittenDraft.model_validate(written).rubric.criteria[0].levels[-1].points==2
invalid(lambda:ai.WrittenDraft.model_validate({**written,"reference_answer":" "}))
invalid(lambda:ai.WrittenDraft.model_validate({**written,"rubric":{"title":"R","criteria":[{"title":"C","levels":[{"label":"A","descriptor":"A","points":1},{"label":"B","descriptor":"B","points":2}]}]}}))
item={"subject_id":1,"model":"test","kind":"single_choice","topic":"Contexto","expected_template_version":0}
invalid(lambda:ai.BatchPlan.model_validate({"title":"Duplicado","items":[item,item]}))
assert len(ai.BatchPlan.model_validate({"title":"Lote","items":[item,{**item,"topic":"Otro"}]}).items)==2
print("AI provider contract checks passed")


# Correction inference is independently gated and never commits a grade.
with patch.dict(os.environ,{"SIMU_AI_CORRECTION_ENABLED":"false"}):
    with patch.object(ai,"generate_json") as provider:
        rejects(503,lambda:ai.propose_correction("test","Justifica","Texto ficticio",rubric,5))
        provider.assert_not_called()
with patch.object(ai,"center_policy",return_value=(True,True,["test"])),patch.dict(os.environ,{"SIMU_AI_CORRECTION_ENABLED":"true","SIMU_AI_ENABLED":"true","SIMU_AI_MODELS":"test"}):
    with patch.object(ai,"generate_json",return_value={"levels":[1],"justification":"Argumento pertinente"}) as provider:
        draft=ai.propose_correction("test","Justifica","Texto ficticio",rubric,5)
        assert draft["suggested_score"]==5 and draft["draft_only"] is True
        assert draft["levels"]==[1] and draft["model"]=="test"
        assert "Texto ficticio" in provider.call_args.args[2]
    for output in ({"levels":[99],"justification":"Texto"},{"levels":[True],"justification":"Texto"},{"levels":["1"],"justification":"Texto"},{"levels":[1,1],"justification":"Texto"},{"levels":[1],"justification":" "},{"levels":[1],"justification":"Texto","score":100}):
        with patch.object(ai,"generate_json",return_value=output):
            rejects(422,lambda:ai.propose_correction("test","Justifica","Texto ficticio",rubric,5))
    with patch.object(ai,"generate_json") as provider:
        rejects(422,lambda:ai.propose_correction("test","Justifica"," ",rubric,5))
        provider.assert_not_called()
print("AI correction proposal contract checks passed")
