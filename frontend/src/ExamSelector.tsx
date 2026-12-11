import {useEffect,useState} from "react";
import ApplicatorRehearsal from "./ApplicatorRehearsal";
import ExamRehearsal,{type RehearsalModel} from "./ExamRehearsal";
import {VisualView,type VisualStimulus} from "./UnitResources";
import QuestionPreview,{type PreviewQuestion} from "./QuestionPreview";
type Model={id:number;subject_id:number;code:string;title:string;version_id:number;version:number;review_status:string;question_count:number};
import {TableView,type DataTable} from "./DataTables";
import {ChartView,type DataChart} from "./DataCharts";
import {GeometryView,ExpressionView,type Geometry,type MathExpression} from "./MathResources";
type Preview={title:string;code:string;version:number;content:{units?:{id:string;title:string;stimulus:VisualStimulus;question_ids:string[]}[];stimulus:{type:string;text:string;geometries?:Geometry[];expressions?:MathExpression[];charts?:DataChart[];tables?:DataTable[]};questions:(PreviewQuestion&{id:string;unit_id?:string;stimulus_text?:string})[]}};
async function api(path:string,method="GET",body?:unknown){
 const r=await fetch("/api/teacher/"+path,{method,headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Operación no disponible ("+r.status+")");return d;
}
export default function ExamSelector({cid,subjectId,current,onSaved}:{cid:number;subjectId:number;current:number|null;onSaved:()=>Promise<void>}){
 const [models,setModels]=useState<Model[]>([]),[selected,setSelected]=useState(current??0),[preview,setPreview]=useState<Preview|null>(null),[solutions,setSolutions]=useState(false),[rehearsal,setRehearsal]=useState(false),[applicatorTraining,setApplicatorTraining]=useState(false),[busy,setBusy]=useState(false),[loaded,setLoaded]=useState(false),[message,setMessage]=useState("");
 useEffect(()=>{let active=true;setLoaded(false);setPreview(null);setRehearsal(false);setSelected(current??0);api("exam-models?subject_id="+subjectId).then(d=>{if(active){setModels(d.models);setLoaded(true)}}).catch(e=>{if(active)setMessage(e.message)});return()=>{active=false}},[cid,subjectId,current]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn()}catch(e){setMessage(e instanceof Error?e.message:"Error inesperado")}finally{setBusy(false)}}
 return <div><h4>Modelo de prueba</h4><p role="status">{message}</p><button type="button" onClick={()=>setApplicatorTraining(v=>!v)}>{applicatorTraining?"Cerrar entrenamiento":"Entrenar aplicación"}</button>{applicatorTraining&&<ApplicatorRehearsal/>}<p>Los modelos iniciales son originales de demostración, no oficiales ni validados pedagógicamente.</p>
 {!loaded?<p>Consultando modelos…</p>:<><label>Modelo y versión<select disabled={busy} value={selected} onChange={e=>{setSelected(Number(e.target.value));setPreview(null);setRehearsal(false);setSolutions(false)}}><option value={0}>Seleccione un modelo</option>{models.map(m=><option key={m.version_id} value={m.version_id}>{m.code} · {m.title} · v{m.version} · {m.question_count} preguntas</option>)}</select></label>
 {!models.length&&<p>No hay modelos de esta materia.</p>}
 <button disabled={busy||!selected} onClick={()=>void act(async()=>{setPreview(await api("exam-models/versions/"+selected));setSolutions(false)})}>Previsualizar</button> <button disabled={busy||!selected||selected===current} onClick={()=>void act(async()=>{await api("convocations/"+cid+"/exam-version","PUT",{exam_version_id:selected});await onSaved();setMessage("Versión vinculada a la convocatoria")})}>Vincular versión</button>
 <p>{current?"Versión vinculada: "+(models.find(m=>m.version_id===current)?.code??current)+" · v"+(models.find(m=>m.version_id===current)?.version??"?"):"Sin modelo vinculado"}</p></>}
 {preview&&<><button type="button" onClick={()=>setRehearsal(v=>!v)}>{rehearsal?"Volver a vista completa":"Ensayar como alumno"}</button>{rehearsal?<ExamRehearsal key={selected} model={preview as RehearsalModel}/>:<article><h4>{preview.title} · v{preview.version}</h4><p>{preview.content.stimulus.text}</p>{preview.content.stimulus.geometries?.map((g,i)=><GeometryView key={i} g={g}/>)}{preview.content.stimulus.expressions?.map((e,i)=><ExpressionView key={i} e={e}/>)}{preview.content.stimulus.charts?.map((c,i)=><ChartView key={i} chart={c}/>)}{preview.content.stimulus.tables?.map((t,i)=><TableView key={i} table={t}/>)}<button onClick={()=>setSolutions(!solutions)}>{solutions?"Ocultar soluciones":"Mostrar soluciones (docente)"}</button>{preview.content.questions.map((q,i)=><div key={q.id}>{q.unit_id&&<><h5>{preview.content.units?.find(u=>u.id===q.unit_id)?.title}</h5><p style={{whiteSpace:"pre-wrap"}}>{preview.content.units?.find(u=>u.id===q.unit_id)?.stimulus.text}</p><VisualView stimulus={preview.content.units?.find(u=>u.id===q.unit_id)?.stimulus??{}}/></>}{q.stimulus_text&&<p style={{whiteSpace:"pre-wrap"}}>{q.stimulus_text}</p>}<h5>Pregunta {i+1}</h5><QuestionPreview key={q.id} q={q} solutions={solutions}/></div>)}</article>}</>}
 </div>
}
