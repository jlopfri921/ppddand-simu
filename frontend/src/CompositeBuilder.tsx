import {useEffect,useState,useRef} from "react";
import UnitListeningEditor from "./UnitListeningEditor";
import UnitResources,{type VisualResources} from "./UnitResources";
type Subject={id:number;name:string};
type Question={id:number;version_id:number;version:number;review_status:string;content:{title:string;prompt:string;type:string;points:string;stimulus:string}};
type Stimulus={id:number;version_id:number;version:number;content:{title:string;text:string}};
type Group={title:string;question_version_ids:number[];rubric_version_id:number};
type RubricOption={id?:number;version?:number;version_id:number;subject_id:number;content:{title:string;criteria:{levels:{points:string}[]}[]}};
type Unit={grouped_rubrics?:Group[];listening?:{mode:"collective"|"individual";repetitions:number;reading_seconds:number;pause_seconds:number;media_ids:number[]};resources?:VisualResources;key:number;title:string;stimulus_version_id:number|null;question_version_ids:number[]};
async function api(path:string,body?:unknown,method=body===undefined?"GET":"POST"){
 const r=await fetch("/api/teacher/"+path,{method,headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Revise los campos del formulario ("+r.status+")");return d;
}
function move<T,>(items:T[],i:number,delta:number){const n=[...items];[n[i],n[i+delta]]=[n[i+delta],n[i]];return n}
export default function CompositeBuilder(){
 const [subjects,setSubjects]=useState<Subject[]>([]),[subject,setSubject]=useState(0),[code,setCode]=useState(""),[title,setTitle]=useState(""),[instructions,setInstructions]=useState(""),[mode,setMode]=useState("faithful"),[duration,setDuration]=useState(60);
 const [units,setUnits]=useState<Unit[]>([{key:1,title:"Unidad 1",stimulus_version_id:null,question_version_ids:[]}]),[nextKey,setNextKey]=useState(2),[active,setActive]=useState(1);
 const [questions,setQuestions]=useState<Question[]>([]),[stimuli,setStimuli]=useState<Stimulus[]>([]),[known,setKnown]=useState<Record<number,Question>>({}),[search,setSearch]=useState(""),[offset,setOffset]=useState(0),[busy,setBusy]=useState(false),[message,setMessage]=useState("");
 const [resultScale,setResultScale]=useState(100);
 const [rubrics,setRubrics]=useState<RubricOption[]>([]);
 useEffect(()=>{let alive=true;api("rubrics").then(d=>{if(alive)setRubrics(old=>Array.from(new Map([...old,...d.rubrics].map((r:RubricOption)=>[r.version_id,r])).values()))}).catch(e=>{if(alive)setMessage(e.message)});return()=>{alive=false}},[]);
 const [weighted,setWeighted]=useState(false),[weights,setWeights]=useState<Record<number,string>>({});
 const [overrides,setOverrides]=useState<Record<number,string>>({});
 const [stimulusOffset,setStimulusOffset]=useState(0),[stimulusKnown,setStimulusKnown]=useState<Record<number,Stimulus>>({});
 useEffect(()=>{api("convocations/catalog").then(d=>setSubjects(d.subjects)).catch(e=>setMessage(e.message))},[]);
 useEffect(()=>{let alive=true;if(subject)api("bank/questions?subject_id="+subject+"&limit=25&offset="+offset+"&search="+encodeURIComponent(search)).then(d=>{if(alive){setQuestions(d.questions);setKnown(old=>({...old,...Object.fromEntries(d.questions.map((q:Question)=>[q.version_id,q]))}))}}).catch(e=>{if(alive)setMessage(e.message)});return()=>{alive=false}},[subject,offset,search]);
 useEffect(()=>{let alive=true;if(subject)api("bank/stimuli?subject_id="+subject+"&limit=50&offset="+stimulusOffset).then(d=>{if(alive){setStimuli(d.stimuli);setStimulusKnown(old=>({...old,...Object.fromEntries(d.stimuli.map((v:Stimulus)=>[v.version_id,v]))}))}}).catch(e=>{if(alive)setMessage(e.message)});return()=>{alive=false}},[subject,stimulusOffset]);
 const weightSum=units.reduce((sum,u)=>sum+Math.round(Number(weights[u.key]||0)*100),0)/100;
 const weightsValid=!weighted||(weightSum===100&&units.every(u=>Number(weights[u.key])>0));
 const selected=units.flatMap(u=>u.question_version_ids),groups=units.flatMap(u=>u.grouped_rubrics??[]),members=new Set(groups.flatMap(g=>g.question_version_ids)),total=selected.filter(id=>!members.has(id)).reduce((sum,id)=>sum+Number(overrides[id]||known[id]?.content.points||0),0),unit=units.find(u=>u.key===active);
 const missingQuestions=Array.from(new Set(selected.filter(id=>!known[id]))).sort((a,b)=>a-b).join(",");
 useEffect(()=>{
  if(!subject||!missingQuestions)return;
  let alive=true;
  const ids=missingQuestions.split(",").map(Number);
  async function restore(){
   const found:Question[]=[];
   const errors:string[]=[];
   // Limit concurrent requests when reopening large, paginated models.
   for(let i=0;i<ids.length&&alive;i+=8){
    const batch=await Promise.allSettled(ids.slice(i,i+8).map(async id=>{
     const q=await api("bank/questions/versions/"+id+"/detail");
     if(q.version_id!==id||q.subject_id!==subject)throw Error("Versión incompatible: "+id);
     return q as Question;
    }));
    for(const result of batch){if(result.status==="fulfilled")found.push(result.value);else errors.push(String(result.reason))}
   }
   if(!alive)return;
   if(found.length)setKnown(old=>({...old,...Object.fromEntries(found.map(q=>[q.version_id,q]))}));
   if(errors.length)setMessage("No se pudieron recuperar todas las versiones seleccionadas. Revise las referencias antes de guardar.");
  }
  void restore();
  return()=>{alive=false};
 },[subject,missingQuestions]);
 const groupValid=units.every(u=>{const ids=(u.grouped_rubrics??[]).flatMap(g=>g.question_version_ids);return new Set(ids).size===ids.length&&(u.grouped_rubrics??[]).every(g=>g.title.trim()&&g.rubric_version_id>0&&g.question_version_ids.length>=2&&g.question_version_ids.every(id=>u.question_version_ids.includes(id)&&!overrides[id]&&(!known[id]||["open_text","short_text"].includes(known[id].content.type))))});
 const missingRubrics=Array.from(new Set(groups.map(g=>g.rubric_version_id).filter(id=>id>0&&!rubrics.some(r=>r.version_id===id)))).sort((a,b)=>a-b).join(",");
 useEffect(()=>{
  if(!subject||!missingRubrics)return;
  let alive=true;
  const ids=new Set(missingRubrics.split(",").map(Number));
  const families=rubrics.filter(r=>r.subject_id===subject&&r.id&&r.version&&r.version>1);
  Promise.all(families.map(async r=>{const d=await api("rubrics/"+r.id+"/versions");return d.versions.filter((v:{id:number})=>ids.has(v.id)).map((v:{id:number;version:number;content:RubricOption["content"]})=>({id:r.id,version:v.version,version_id:v.id,subject_id:r.subject_id,content:v.content}))})).then(found=>{
   if(alive&&found.flat().length)setRubrics(old=>Array.from(new Map([...old,...found.flat()].map(r=>[r.version_id,r])).values()));
  }).catch(e=>{if(alive)setMessage(e.message)});
  return()=>{alive=false};
 },[subject,missingRubrics,rubrics]);
 const groupTotal=groups.reduce((sum,g)=>{const r=rubrics.find(r=>r.version_id===g.rubric_version_id);return sum+(r?.content.criteria.reduce((v,c)=>v+Number(c.levels[c.levels.length-1].points),0)??0)},0);
 const totalKnown=selected.filter(id=>!members.has(id)).every(id=>known[id])&&groups.every(g=>rubrics.some(r=>r.version_id===g.rubric_version_id));
 function update(key:number,patch:Partial<Unit>){setUnits(old=>old.map(u=>u.key===key?{...u,...patch}:u))}
 function transferQuestion(source:number,destination:number,id:number){
   if(source===destination)return;
   setUnits(old=>{
     const from=old.find(u=>u.key===source),to=old.find(u=>u.key===destination);
     if(!from||!to||!from.question_version_ids.includes(id)||to.question_version_ids.includes(id)||from.grouped_rubrics?.some(g=>g.question_version_ids.includes(id)))return old;
     const q=known[id],common=to.stimulus_version_id?stimulusKnown[to.stimulus_version_id]:undefined;
     if(common&&q?.content.stimulus&&q.content.stimulus!==common.content.text){return old}
     return old.map(u=>u.key===source?{...u,question_version_ids:u.question_version_ids.filter(v=>v!==id)}:u.key===destination?{...u,question_version_ids:[...u.question_version_ids,id]}:u)
   })
 }
 function changeSubject(value:number){if(selected.length&&!window.confirm("Cambiar de materia elimina las preguntas seleccionadas. ¿Continuar?"))return;setSubject(value);setUnits([{key:1,title:"Unidad 1",stimulus_version_id:null,question_version_ids:[]}]);setActive(1);setNextKey(2);setKnown({});setOverrides({});setWeights({});setWeighted(false);setQuestions([]);setStimuli([]);setStimulusKnown({});setStimulusOffset(0);setOffset(0);setSearch("")}
 const [draftId,setDraftId]=useState<number|null>(null),[revision,setRevision]=useState(0),[draftStatus,setDraftStatus]=useState(""),[saved,setSaved]=useState(""),[conflict,setConflict]=useState(false),[saving,setSaving]=useState(false);
 const lock=useRef(false);
 const [history,setHistory]=useState<{id:number;subject_id:number;code:string;title:string;version_id:number;version:number;question_count:number}[]>([]);
 const [showHistory,setShowHistory]=useState(false);
 const [target,setTarget]=useState<{id:number;version:number}|null>(null);
 async function loadHistory(){try{const d=await api("exam-models");setHistory(d.models);setShowHistory(true)}catch(e){setMessage(e instanceof Error?e.message:"Error de historial")}}
 async function openModel(m:typeof history[number],copy:boolean){
  if(lock.current||busy||saving)return;
  if(subject&&!window.confirm("¿Sustituir el contenido local por el modelo seleccionado?"))return;
  lock.current=true;setBusy(true);
  try{
   const d=await api("exam-models/versions/"+m.version_id),c=d.content;
   if(!Array.isArray(c.units)||!c.units.length||!Array.isArray(c.questions)||c.questions.some((q:any)=>!q.bank_question_version_id))throw Error("Solo se pueden editar modelos compuestos con referencias al banco");
   if(!copy&&history.some(v=>v.id===m.id&&v.version>m.version))throw Error("Seleccione la versión más reciente para editar");
   const restored:Unit[]=c.units.map((u:any,i:number)=>({key:i+1,title:u.title,stimulus_version_id:u.stimulus_version_id??null,question_version_ids:c.questions.filter((q:any)=>q.unit_id===u.id).map((q:any)=>q.bank_question_version_id),grouped_rubrics:(u.grouped_rubrics??[]).map((g:any)=>({title:g.title,rubric_version_id:g.rubric_version_id,question_version_ids:g.question_ids.map((id:string)=>{const q=c.questions.find((q:any)=>q.id===id);if(!q)throw Error("Referencia de grupo incompatible");return q.bank_question_version_id})})),listening:u.listening,resources:{image_ids:(u.stimulus?.images??[]).map((x:any)=>x.id),tables:u.stimulus?.tables??[],charts:u.stimulus?.charts??[],geometries:u.stimulus?.geometries??[],expressions:u.stimulus?.expressions??[]}}));
   setSubject(m.subject_id);setCode(copy?"":m.code);setTitle(copy?m.title.slice(0,150)+" (copia)":m.title);setInstructions(c.stimulus?.text??"");setMode(c.evaluation?.mode??"faithful");setDuration(c.evaluation?.duration_minutes??60);setResultScale(c.result_scale??0);
   setUnits(restored);setActive(1);setNextKey(restored.length+1);setWeighted(c.units.some((u:any)=>u.weight!=null));setWeights(Object.fromEntries(c.units.map((u:any,i:number)=>[i+1,u.weight==null?"":String(u.weight)])));setOverrides(Object.fromEntries(c.questions.filter((q:any)=>q.original_points!=null&&Number(q.points)!==Number(q.original_points)).map((q:any)=>[q.bank_question_version_id,String(q.points)])));
   setKnown({});setStimulusKnown({});setQuestions([]);setStimuli([]);setOffset(0);setStimulusOffset(0);setSearch("");
   setDraftId(null);setRevision(0);setSaved("");setConflict(false);setTarget(copy?null:{id:m.id,version:m.version});setDraftStatus(copy?"Copia independiente: indique un código nuevo":"Editando una nueva versión de "+m.code);setShowHistory(false);
  }catch(e){setMessage(e instanceof Error?e.message:"Error al abrir modelo")}finally{lock.current=false;setBusy(false)}
 }

 const [drafts,setDrafts]=useState<{id:number;subject_id:number;title:string;revision:number;updated_at:string}[]>([]);
 const [showDrafts,setShowDrafts]=useState(false);
 async function refreshDrafts(){try{const d=await api("exam-drafts");setDrafts(d.drafts);setShowDrafts(true)}catch(e){setDraftStatus(e instanceof Error?e.message:"No se pudieron consultar los borradores")}}
 async function restoreDraft(id:number){
  if(lock.current||busy||saving)return;
  if((dirty||draftId===null&&subject)&&!window.confirm("¿Descartar los cambios locales y abrir el borrador seleccionado?"))return;
  lock.current=true;setBusy(true);
  try{
   const d=await api("exam-drafts/"+id),p=d.payload;
   if(!p||p.subject_id!==d.subject_id||!Array.isArray(p.units)||!p.units.length||p.units.length>20||p.units.some((u:Unit)=>!u||!Array.isArray(u.question_version_ids)||typeof u.title!=="string"))throw Error("Formato de borrador incompatible");
   const restored:Unit[]=p.units.map((u:any,i:number)=>({key:i+1,title:u.title,stimulus_version_id:u.stimulus_version_id??null,question_version_ids:u.question_version_ids,grouped_rubrics:u.grouped_rubrics??[],listening:u.listening,resources:Object.fromEntries(["image_ids","tables","charts","geometries","expressions"].filter(k=>u[k]!==undefined).map(k=>[k,u[k]]))}));
   setSubject(d.subject_id);setCode(p.code??"");setTitle(p.title??"");setInstructions(p.instructions??"");setMode(p.evaluation?.mode??"faithful");setDuration(p.evaluation?.duration_minutes??60);setResultScale(p.result_scale??0);
   setUnits(restored);setActive(1);setNextKey(restored.length+1);setWeighted(p.units.some((u:any)=>u.weight!=null));setWeights(Object.fromEntries(p.units.map((u:any,i:number)=>[i+1,u.weight==null?"":String(u.weight)])));setOverrides(Object.assign({},...p.units.map((u:any)=>u.points_override??{})));
   setKnown({});setStimulusKnown({});setQuestions([]);setStimuli([]);setOffset(0);setStimulusOffset(0);setSearch("");
   setTarget(null);setDraftId(d.id);setRevision(d.revision);setSaved(JSON.stringify(p));setConflict(false);setDraftStatus("Borrador recuperado · revisión "+d.revision);setShowDrafts(false);
  }catch(e){setDraftStatus(e instanceof Error?e.message:"Error de recuperación")}finally{lock.current=false;setBusy(false)}
 }
 async function removeDraft(id:number,rev:number){
  if(lock.current||busy||saving||id===draftId||!window.confirm("¿Eliminar este borrador? Las versiones definitivas no se eliminarán."))return;
  lock.current=true;setBusy(true);
  try{await api("exam-drafts/"+id+"?expected_revision="+rev,undefined,"DELETE");await refreshDrafts();setDraftStatus("Borrador eliminado")}catch(e){setDraftStatus(e instanceof Error?e.message:"Error de eliminación")}finally{lock.current=false;setBusy(false)}
 }

 const payload={subject_id:subject,code,title,instructions,result_scale:resultScale||null,units:units.map(({key,title,stimulus_version_id,question_version_ids,resources,listening,grouped_rubrics})=>({...resources,listening,grouped_rubrics:grouped_rubrics??[],title,stimulus_version_id,question_version_ids,weight:weighted?weights[key]:null,points_override:Object.fromEntries(question_version_ids.filter(id=>overrides[id]!==undefined&&overrides[id]!=="").map(id=>[id,overrides[id]]))})),evaluation:{mode,duration_minutes:mode==="faithful"?60:duration,warning_minutes:[10,5,1].filter(n=>n<(mode==="faithful"?60:duration))}};
 const serialized=JSON.stringify(payload);
 const dirty=draftId!==null&&saved!==serialized;
 async function persist(){
  if(!subject||lock.current||conflict)return;
  lock.current=true;setSaving(true);setDraftStatus("Guardando…");
  try{const d=await api(draftId===null?"exam-drafts":"exam-drafts/"+draftId,{subject_id:subject,title,payload,expected_revision:draftId===null?null:revision},draftId===null?"POST":"PUT");setDraftId(d.id);setRevision(d.revision);setSaved(serialized);setDraftStatus("Borrador guardado · revisión "+d.revision)}
  catch(e){setConflict(true);setDraftStatus((e instanceof Error?e.message:"Error de guardado")+". Autoguardado detenido; conserve esta página.")}
  finally{lock.current=false;setSaving(false)}
 }
 useEffect(()=>{if(!dirty||conflict||busy||saving)return;const t=window.setTimeout(()=>void persist(),1500);return()=>window.clearTimeout(t)},[serialized,draftId,revision,saved,conflict,busy,saving]);
 useEffect(()=>{if(!dirty&&!saving)return;const warn=(e:BeforeUnloadEvent)=>{e.preventDefault();e.returnValue=""};window.addEventListener("beforeunload",warn);return()=>window.removeEventListener("beforeunload",warn)},[dirty,saving]);
 async function save(){if(lock.current||selected.some(id=>!known[id]||known[id].review_status==="archived"))return;setBusy(true);setMessage("");try{const d=await api(target?"exam-models/"+target.id+"/versions":"exam-models/composite",target?{...payload,expected_version:target.version}:payload);if(target)setTarget({id:target.id,version:d.version});setMessage("Modelo guardado: versión "+d.version_id+" · "+d.question_count+" preguntas. Pendiente de revisión.")}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false)}}
 return <div><h2>Constructor de exámenes</h2><p>Seleccione preguntas existentes y organícelas en unidades. Los modelos guardan versiones fijas; no son pruebas oficiales.</p><p role="status">{message}</p><button type="button" disabled={busy||saving} onClick={()=>void loadHistory()}>Historial de modelos</button>{showHistory&&<section><h3>Versiones disponibles</h3>{history.map(m=><article key={m.version_id}><strong>{m.code} · {m.title} · v{m.version}</strong><p>{m.question_count} preguntas</p><button type="button" disabled={busy||saving||history.some(v=>v.id===m.id&&v.version>m.version)} onClick={()=>void openModel(m,false)}>Editar nueva versión</button><button type="button" disabled={busy||saving} onClick={()=>void openModel(m,true)}>Duplicar</button></article>)}<button type="button" onClick={()=>setShowHistory(false)}>Cerrar historial</button></section>}{target&&<p>Edición de versión sucesiva · base v{target.version}</p>}<p role="status">{draftStatus}{dirty?" · Cambios pendientes":""}</p><button type="button" disabled={busy||saving} onClick={()=>void refreshDrafts()}>Mis borradores</button>{showDrafts&&<section><h3>Mis borradores</h3>{!drafts.length&&<p>No hay borradores guardados.</p>}{drafts.map(d=><article key={d.id}><strong>{d.title}</strong><p>{subjects.find(s=>s.id===d.subject_id)?.name??d.subject_id} · revisión {d.revision} · {new Date(d.updated_at).toLocaleString("es-ES")}</p><button type="button" disabled={busy||saving} onClick={()=>void restoreDraft(d.id)}>Abrir</button><button type="button" disabled={busy||saving||draftId===d.id} onClick={()=>void removeDraft(d.id,d.revision)}>Eliminar</button></article>)}<button type="button" onClick={()=>setShowDrafts(false)}>Cerrar listado</button></section>}<button type="button" disabled={!subject||busy||conflict||saving||!!target} onClick={()=>void persist()}>{draftId===null?"Crear borrador y activar autoguardado":"Guardar borrador ahora"}</button>{conflict&&<button type="button" onClick={()=>{if(window.confirm("¿Guardar una copia independiente de los cambios actuales?")){setDraftId(null);setRevision(0);setConflict(false);setDraftStatus("Pulse Crear borrador para guardar la copia")}}}>Preparar copia independiente</button>}<form onSubmit={e=>{e.preventDefault();void save()}}><fieldset disabled={busy}><legend>Datos del modelo</legend><label>Materia<select required disabled={draftId!==null||saving||!!target} value={subject} onChange={e=>changeSubject(Number(e.target.value))}><option value={0} disabled>Seleccione</option>{subjects.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label><label>Código<input required readOnly={!!target} pattern="[A-Z0-9][A-Z0-9_-]{2,39}" value={code} onChange={e=>setCode(e.target.value.toUpperCase())}/></label><label>Título<input required readOnly={!!target} maxLength={160} value={title} onChange={e=>setTitle(e.target.value)}/></label><label>Instrucciones<textarea maxLength={12000} value={instructions} onChange={e=>setInstructions(e.target.value)}/></label><label>Modalidad<select value={mode} onChange={e=>{const next=e.target.value;setMode(next);if(next==="faithful")setUnits(old=>old.map(u=>u.listening?{...u,listening:{...u.listening,mode:"collective"}}:u))}}><option value="faithful">Simulación fiel</option><option value="training">Entrenamiento libre</option></select></label><label>Escala interna de resultados<select value={resultScale} onChange={e=>setResultScale(Number(e.target.value))}><option value={0}>Solo puntuación bruta o ponderada</option>{[10,100,500,1000].map(v=><option key={v} value={v}>0–{v}</option>)}</select></label><p>Conversión lineal interna; no equivale a una escala oficial ni a una calificación de Séneca.</p><label>Minutos<input required type="number" min={5} max={240} disabled={mode==="faithful"} value={mode==="faithful"?60:duration} onChange={e=>setDuration(Number(e.target.value))}/></label></fieldset>
 <fieldset disabled={busy||!subject}><legend>Unidades y orden</legend><label className="role-option"><input type="checkbox" checked={weighted} onChange={e=>setWeighted(e.target.checked)}/>Ponderar unidades</label>{weighted&&<p role="status">Suma de pesos: {weightSum.toFixed(2)} %. Debe ser 100 %.</p>}{units.map((u,i)=><section key={u.key}><label>Unidad {i+1}<input required maxLength={160} value={u.title} onChange={e=>update(u.key,{title:e.target.value})}/></label>{weighted&&<label>Peso de la unidad (%)<input type="number" required min="0.01" max="100" step="0.01" value={weights[u.key]??""} onChange={e=>setWeights(old=>({...old,[u.key]:e.target.value}))}/></label>}<label>Estímulo común<select value={u.stimulus_version_id??0} onChange={e=>update(u.key,{stimulus_version_id:Number(e.target.value)||null})}><option value={0}>Sin estímulo común</option>{u.stimulus_version_id&&!stimuli.some(s=>s.version_id===u.stimulus_version_id)&&<option value={u.stimulus_version_id}>{stimulusKnown[u.stimulus_version_id]?.content.title??"Estímulo seleccionado"}</option>}{stimuli.map(s=><option key={s.version_id} value={s.version_id}>{s.content.title} · v{s.version}</option>)}</select></label><button type="button" disabled={!stimulusOffset} onClick={()=>setStimulusOffset(v=>Math.max(0,v-50))}>Estímulos anteriores</button> <button type="button" disabled={stimuli.length<50} onClick={()=>setStimulusOffset(v=>v+50)}>Más estímulos</button> <button type="button" aria-pressed={active===u.key} onClick={()=>setActive(u.key)}>{active===u.key?"Unidad activa":"Seleccionar para añadir preguntas"}</button> <button type="button" disabled={i===0} onClick={()=>setUnits(move(units,i,-1))}>Subir unidad</button> <button type="button" disabled={i===units.length-1} onClick={()=>setUnits(move(units,i,1))}>Bajar unidad</button> <button type="button" disabled={units.length===1} onClick={()=>{if(window.confirm("¿Eliminar unidad y sus selecciones?")){const n=units.filter(x=>x.key!==u.key);setUnits(n);if(active===u.key)setActive(n[0].key)}}}>Eliminar unidad</button><UnitListeningEditor key={"audio-"+subject+"-"+u.key} subject={subject} faithful={mode==="faithful"} value={u.listening} onChange={listening=>update(u.key,{listening})}/><UnitResources key={subject+"-"+u.key} subject={subject} value={u.resources??{}} onChange={resources=>update(u.key,{resources})}/><ol>{u.question_version_ids.map((id,j)=><li key={id}>{known[id]?.content.title??id} · original: {known[id]?.content.points??"?"} puntos <label>Puntuación personalizada<input disabled={members.has(id)} type="number" min="0.01" max="100" step="0.01" placeholder={known[id]?.content.points??""} value={overrides[id]??""} onChange={e=>setOverrides(old=>({...old,[id]:e.target.value}))}/></label><button type="button" onClick={()=>setOverrides(old=>{const n={...old};delete n[id];return n})}>Restaurar original</button> <button type="button" disabled={j===0} onClick={()=>update(u.key,{question_version_ids:move(u.question_version_ids,j,-1)})}>Subir</button> <button type="button" disabled={j===u.question_version_ids.length-1} onClick={()=>update(u.key,{question_version_ids:move(u.question_version_ids,j,1)})}>Bajar</button> <button type="button" disabled={members.has(id)} onClick={()=>update(u.key,{question_version_ids:u.question_version_ids.filter(v=>v!==id)})}>Quitar</button>{units.length>1&&<label>Trasladar pregunta<select disabled={members.has(id)} value="" onChange={e=>{const dest=units.find(v=>v.key===Number(e.target.value));if(!dest)return;const common=dest.stimulus_version_id?stimulusKnown[dest.stimulus_version_id]:undefined;const q=known[id];if(common&&q?.content.stimulus&&q.content.stimulus!==common.content.text){setMessage("La pregunta tiene un estímulo incompatible con la unidad de destino.");return}transferQuestion(u.key,dest.key,id);setMessage("Pregunta trasladada.")}}><option value="">Seleccione destino</option>{units.filter(v=>v.key!==u.key).map(v=><option key={v.key} value={v.key}>{v.title}</option>)}</select></label>}</li>)}</ol><fieldset><legend>Rúbricas agrupadas</legend><p>Una puntuación por bloque de respuestas escritas. Quite las puntuaciones personalizadas antes de agrupar. Los modelos agrupados todavía no pueden publicarse.</p>{(u.grouped_rubrics??[]).map((g,gi)=>{const change=(patch:Partial<Group>)=>update(u.key,{grouped_rubrics:(u.grouped_rubrics??[]).map((v,j)=>j===gi?{...v,...patch}:v)});return <fieldset key={gi}><legend>Grupo {gi+1}</legend><label>Título<input required maxLength={160} value={g.title} onChange={e=>change({title:e.target.value})}/></label><label>Rúbrica<select required value={g.rubric_version_id||""} onChange={e=>change({rubric_version_id:Number(e.target.value)})}><option value="">Seleccione</option>{g.rubric_version_id>0&&!rubrics.some(r=>r.version_id===g.rubric_version_id)&&<option value={g.rubric_version_id}>Versión histórica {g.rubric_version_id}</option>}{rubrics.filter(r=>r.subject_id===subject).map(r=><option key={r.version_id} value={r.version_id}>{r.content.title} · versión {r.version_id}</option>)}</select></label>{u.question_version_ids.filter(id=>g.question_version_ids.includes(id)||(!members.has(id)&&!overrides[id]&&known[id]&&["open_text","short_text"].includes(known[id].content.type))).map(id=><label className="role-option" key={id}><input type="checkbox" checked={g.question_version_ids.includes(id)} onChange={e=>change({question_version_ids:e.target.checked?[...g.question_version_ids,id]:g.question_version_ids.filter(v=>v!==id)})}/>{known[id]?.content.title??"Versión "+id}</label>)}<p>{g.question_version_ids.length} respuestas (mínimo 2)</p><button type="button" onClick={()=>{if(window.confirm("¿Eliminar este grupo? Se conservarán las preguntas."))update(u.key,{grouped_rubrics:(u.grouped_rubrics??[]).filter((_,j)=>j!==gi)})}}>Eliminar grupo</button></fieldset>})}<button type="button" disabled={(u.grouped_rubrics??[]).length>=20} onClick={()=>update(u.key,{grouped_rubrics:[...(u.grouped_rubrics??[]),{title:"Bloque "+((u.grouped_rubrics??[]).length+1),question_version_ids:[],rubric_version_id:0}]})}>Añadir rúbrica agrupada</button></fieldset></section>)}<button type="button" disabled={units.length>=20} onClick={()=>{setUnits([...units,{key:nextKey,title:"Unidad "+(units.length+1),stimulus_version_id:null,question_version_ids:[]}]);setActive(nextKey);setNextKey(nextKey+1)}}>Añadir unidad</button></fieldset>
 <fieldset disabled={busy||!subject}><legend>Banco de preguntas · {unit?.title}</legend><label>Buscar<input maxLength={160} value={search} onChange={e=>{setSearch(e.target.value);setOffset(0)}}/></label>{questions.map(q=><article key={q.version_id}><strong>{q.content.title}</strong><p>{q.content.prompt}</p><small>v{q.version} · {q.review_status} · {q.content.points} puntos</small><button type="button" disabled={!unit||selected.length>=100||q.review_status==="archived"||selected.some(id=>known[id]?.id===q.id)} onClick={()=>{if(unit)update(unit.key,{question_version_ids:[...unit.question_version_ids,q.version_id]})}}>Añadir a unidad</button></article>)}<button type="button" disabled={!offset} onClick={()=>setOffset(Math.max(0,offset-25))}>Página anterior</button> <button type="button" disabled={questions.length<25} onClick={()=>setOffset(offset+25)}>Página siguiente</button></fieldset>
 <p>{units.length} unidades · {selected.length} preguntas · {totalKnown?(total+groupTotal).toFixed(2):"—"} puntos máximos · {groups.length} bloques conjuntos</p><button disabled={busy||!subject||!weightsValid||!groupValid||selected.some(id=>!known[id]||known[id].review_status==="archived")||units.some(u=>!u.question_version_ids.length||(u.listening&&!u.listening.media_ids.length))}>{target?"Crear nueva versión":"Guardar modelo completo"}</button></form></div>
}
