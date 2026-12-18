import {gradeLabel} from "./educationGrades"
import {Plan} from "./Workbench"
import {LanguageGrid,validRows,type Allocation} from "./LanguageGrid";
import {useEffect,useState} from "react";
type Group={id:number;name:string;capacity:number;grade_code?:string;start_year:number};
type Subject={id:number;name:string;code:string;language?:string};
type Purpose="technical"|"simulation";
const purposeLabel=(p?:Purpose)=>p==="simulation"?"Simulacro educativo · no oficial":"Ensayo técnico · solo datos ficticios";
type Source={id:number;revision:number;subject:string;title:string};
type Model={grade_code?:string|null;publication_status?:string;subject_id:number;version_id:number;version:number;title:string;code:string;evaluation_mode:string|null;duration_minutes:number|null;listening_mode:string|null;question_count:number};
type Campaign={id:number;title:string;subject_name:string;model_title:string;mode:string;duration_minutes:number;group_count:number};
type Detail={campaign:{title:string;mode:string;duration_minutes:number};convocations:{id:number;group_name:string;scheduled_at:string;status:string;purpose?:Purpose}[]};
async function api(path:string,body?:unknown){const r=await fetch("/api/teacher/"+path,{method:body===undefined?"GET":"POST",headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Revise los campos o permisos");return d}
function localDate(){const d=new Date();return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16)}
const modeLabel=(m:string)=>m==="faithful"?"Simulación fiel":"Entrenamiento libre";
const status:Record<string,string>={draft:"Borrador",open:"Abierta",closed:"Cerrada",cancelled:"Cancelada"};
type SeriesSummary={id:number;title:string;minimum_break_minutes:number;part_count:number;convocation_count:number};
type SeriesDetail={series:{id:number;title:string;minimum_break_minutes:number};parts:{campaign_id:number;day_number:number;part_number:number;subject_name:string;model_title:string;duration_minutes:number;convocations:{id:number;group_id:number;group_name:string;scheduled_at:string;status:string;purpose?:Purpose;roster_count:number;participant_count:number;submitted_count:number}[]}[]};
type Slot={version:number;date:string};
type RosterMatrix={parts:{id:number;day_number:number;part_number:number;subject_code:string;status:string}[];attendance:{position:number;convocation_id:number;attendance:string}[]};
const attendanceLabels:Record<string,string>={not_applicable:"No corresponde",not_prepared:"Sin preparar",not_started:"Sin acceso",started:"Iniciada",paused:"Suspendida",awaiting_reconnection:"Reconexión pendiente",voluntary:"Entregada",submitted:"Entregada",timeout:"Tiempo agotado",teacher_close:"Cierre docente",not_started_closed:"Cerrada sin acceso",absent:"Ausente"};
function SeriesRoster({seriesId,groups}:{seriesId:number;groups:{id:number;name:string}[]}){
 const [groupId,setGroupId]=useState(0),[count,setCount]=useState(30),[matrix,setMatrix]=useState<RosterMatrix|null>(null),[busy,setBusy]=useState(false),[message,setMessage]=useState("");
 const path="campaigns/diagnostic-series/"+seriesId+"/groups/"+groupId+"/roster";
 const positions=[...new Set(matrix?.attendance.map(r=>r.position)??[])].sort((a,b)=>a-b);
 async function act(create=false){setBusy(true);setMessage("");try{if(create){const r=await fetch("/api/teacher/"+path,{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({count}),cache:"no-store"});const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Revise el censo");setMessage(d.created?"Censo creado":"Censo ya establecido")}setMatrix(await api(path))}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false)}}
 return <section><h4>Censo maestro y asistencia</h4><p>Mantenga la misma correspondencia entre posiciones y alumnos en todas las partes. No introduzca nombres reales.</p><label>Grupo<select disabled={busy} value={groupId} onChange={e=>{setGroupId(Number(e.target.value));setMatrix(null);setMessage("")}}><option value={0}>Seleccione grupo</option>{groups.map(g=><option key={g.id} value={g.id}>{g.name}</option>)}</select></label><button disabled={busy||!groupId} onClick={()=>void act()}>Consultar censo</button><label>Número de participantes<input type="number" min={1} max={1000} step={1} disabled={busy} value={count} onChange={e=>setCount(Number(e.target.value))}/></label><button disabled={busy||!groupId||!Number.isInteger(count)||count<1||count>1000||positions.length>0} onClick={()=>{if(window.confirm("¿Establecer el censo? Las posiciones se conservarán durante toda la serie."))void act(true)}}>Establecer censo</button><p role="status">{message}</p>{matrix&&<><p>{positions.length} participantes censados</p><div style={{overflowX:"auto"}}><table><thead><tr><th>Plaza</th>{matrix.parts.map(p=><th key={p.id}>{p.subject_code} P{p.part_number} · J{p.day_number}</th>)}</tr></thead><tbody>{positions.map(pos=><tr key={pos}><th>{String(pos).padStart(3,"0")}</th>{matrix.parts.map(p=>{const state=matrix.attendance.find(r=>r.position===pos&&r.convocation_id===p.id)?.attendance??"not_prepared";return <td key={p.id}>{attendanceLabels[state]??state}</td>})}</tr>)}</tbody></table></div><p>Las ausencias acreditadas se registran desde Supervisión. Un intento cerrado sin acceso no equivale automáticamente a una ausencia acreditada.</p></>}</section>
}
async function prepareExample(source:Source,subject:Subject,visual:string,models:Model[],refreshModels:()=>Promise<Model[]>){
  const body={visual,sources:[{id:source.id,revision:source.revision}]}
  const preview=await api("session-plans/preview",body)
  if(!window.confirm(preview.parts.map((p:{title:string})=>p.title).join("\n")+"\nCrear o reutilizar dos borradores y sus versiones técnicas para el ensayo. Se sustituirá la selección de esta materia. No se publicarán para uso educativo."))return
  const created=await api("session-plans/create",body)
  try{
   const drafts=await Promise.all(created.parts.map((p:{id:number})=>api("exam-drafts/"+p.id)))
   if(drafts.length!==2||drafts.some(d=>d.revision!==1||d.subject_id!==subject.id))throw Error("Hay borradores modificados. Revisa y guarda sus versiones desde el constructor.")
   const ids:number[]=[]
   for(const draft of drafts){
    const previous=models.find(m=>m.subject_id===subject.id&&m.code===draft.payload.code&&m.version===1)
    ids.push(previous?.version_id??(await api("exam-drafts/"+draft.id+"/publish?expected_revision=1",{})).version_id)
   }
   const latest=await refreshModels()
   if(!ids.every(id=>latest.some(m=>m.version_id===id&&m.evaluation_mode==="faithful"&&m.duration_minutes===30)))throw Error("Revisa las versiones en el constructor.")
   return ids
  }catch(e){await refreshModels();throw e}
 }
function DiagnosticPlanner({groups,subjects,models,refreshModels,onCreated,view,advanced,next}:{advanced:boolean;next:()=>void;view:string;refreshModels:()=>Promise<Model[]>;groups:Group[];subjects:Subject[];models:Model[];onCreated:()=>Promise<void>}){
 const [title,setTitle]=useState(""),[selected,setSelected]=useState<number[]>([]),[rest,setRest]=useState(15),[slots,setSlots]=useState<Slot[]>(()=>Array.from({length:6},()=>({version:0,date:""}))),[overrides,setOverrides]=useState<Record<string,string>>({}),[items,setItems]=useState<SeriesSummary[]>([]),[detail,setDetail]=useState<SeriesDetail|null>(null),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[review,setReview]=useState(false);
 const [purpose,setPurpose]=useState<Purpose>("simulation");
 const [stage,setStage]=useState(0)
 const [level,setLevel]=useState("")
 const [created,setCreated]=useState(false)
 const levels=[...new Set(groups.map(g=>g.grade_code).filter(Boolean))]
 const visibleGroups=groups.filter(g=>!level||level===g.grade_code)
 function move(n:number){
   setStage(n);setReview(n===4);setMessage("")
   requestAnimationFrame(()=>{const el=document.getElementById("plan-progress");el?.focus();el?.scrollIntoView({block:"start"})})
 }
 const [days,setDays]=useState(["","",""])
 const [sources,setSources]=useState<Source[]>([])
 const [sourceError,setSourceError]=useState(false)
 const [visual,setVisual]=useState("modern")
 useEffect(()=>{api("session-plans/sources").then(d=>setSources(d.sources)).catch(()=>setSourceError(true))},[])
 const available=models.filter(m=>m.evaluation_mode==="faithful"&&m.duration_minutes&&(purpose==="technical"||m.publication_status==="published"));
 async function load(){setItems((await api("campaigns/diagnostic-series")).series)}
 useEffect(()=>{load().catch(e=>setMessage(e.message))},[]);
 function updateSlot(index:number,patch:Partial<Slot>){setSlots(old=>old.map((slot,i)=>i===index?{...slot,...patch}:slot))}
 const dateFor=(i:number,g:number)=>overrides[i+":"+g]??slots[i].date;
 const [dayCount,setDayCount]=useState(3)
 const dayCodes=days.slice(0,dayCount)
 const splitDay=dayCodes.indexOf("@parallel")
 const split=splitDay>=0
 const [rows,setRows]=useState<Allocation[]>([])
 const [pairs,setPairs]=useState<Record<string,number>>({})
 const langs=subjects.filter(s=>s.language&&s.code!=="LEN"&&s.code!=="MAT").sort((a,b)=>a.id-b.id)
 const used=langs.filter(s=>rows.some(r=>r.counts[s.id]>0))
 const groupsForPlan=split?rows.map(r=>r.group_id):selected
 const gradeCodes=new Set(groups.filter(g=>groupsForPlan.includes(g.id)&&g.grade_code).map(g=>g.grade_code))
 const compatible=available.filter(m=>!m.grade_code||!gradeCodes.size||(gradeCodes.size===1&&gradeCodes.has(m.grade_code)))
 const subjectsForSeries=subjects.filter(s=>["LEN","MAT"].includes(s.code)||langs.some(l=>l.id===s.id))
 const subjectAt=(day:number)=>subjectsForSeries.find(s=>s.code===dayCodes[day])
 function clearVersions(){
  setSlots(old=>old.map(s=>({...s,version:0})));setPairs({});setMessage("")
 }
 function changePurpose(value:Purpose){setPurpose(value);clearVersions()}
 function changeDay(day:number,code:string){
  if(code==="@parallel"){
   setRows(selected.map(id=>rows.find(r=>r.group_id===id)??{group_id:id,total:groups.find(g=>g.id===id)!.capacity,counts:{}}))
   const previous=langs.find(l=>l.code===days[day])
   if(previous)setPairs(old=>({...old,[previous.id+"-"+day*2]:slots[day*2].version,[previous.id+"-"+(day*2+1)]:slots[day*2+1].version}))
  }
  setDays(old=>old.map((v,k)=>k===day?code:v))
  setSlots(old=>old.map((s,i)=>Math.floor(i/2)===day?{...s,version:0}:s));setMessage("")
 }
 const parts=slots.slice(0,dayCount*2).flatMap((slot,i)=>{
  const choices=Math.floor(i/2)===splitDay?used.map(l=>({subject:l,version:pairs[l.id+"-"+i]??0})):[{subject:undefined,version:slot.version}]
  return choices.map(({subject,version})=>({i,subject,version,model:compatible.find(m=>m.version_id===version&&m.subject_id===(subject??subjectAt(Math.floor(i/2)))?.id)}))
 })
 const datesOk=slots.slice(0,dayCount*2).every((_,i)=>groupsForPlan.every(g=>Number.isFinite(Date.parse(dateFor(i,g)))))
 const madrid=new Intl.DateTimeFormat("sv-SE",{timeZone:"Europe/Madrid"})
 function checkSchedule(){
  if(!datesOk)return "Indica fecha y hora para las dos partes de cada jornada."
  for(const g of groupsForPlan){
   let last=""
   for(let day=0;day<dayCount;day++){
    const a=new Date(dateFor(day*2,g)),b=new Date(dateFor(day*2+1,g))
    const label=(groups.find(x=>x.id===g)?.name??"Grupo")+" · Jornada "+(day+1)+". "
    if(madrid.format(a)!==madrid.format(b)||b<a)return label+"Las dos partes deben ir el mismo día y en orden."
    if(madrid.format(a)<=last)return label+"Elige una fecha posterior a la jornada anterior."
    last=madrid.format(a)
   }
  }
  return !Number.isInteger(rest)||rest<0||rest>240?"El descanso debe ser de 0 a 240 minutos enteros.":""
 }
 const issues=[
  !title.trim()?"Escribe el título del plan.":!groupsForPlan.length?"Selecciona al menos un grupo.":gradeCodes.size>1?"Selecciona grupos del mismo nivel educativo.":"",
  dayCodes.includes("")?"Elige la materia de cada jornada.":split&&(!validRows(rows,groups,langs)||!used.length)?"El reparto por idiomas debe sumar el total de cada grupo.":"",
  parts.some(p=>!p.model)?"Elige un modelo compatible para cada parte.":new Set(parts.map(p=>p.version)).size!==parts.length?"Elige versiones diferentes para cada parte.":"",
  checkSchedule()
 ]
 const labels=["Curso y grupos","Materias","Modelos","Horarios y apoyos","Confirmación"]
 const showing=(n:number)=>!review&&(advanced||stage===n)
 const valid=issues.every(x=>!x)&&dayCodes.every(Boolean)&&!!title.trim()&&groupsForPlan.length>0&&(!split||validRows(rows,groups,langs)&&used.length>0)
  &&parts.every(({model,i})=>model&&groupsForPlan.every(g=>dateFor(i,g)&&Number.isFinite(Date.parse(dateFor(i,g)))))
  &&new Set(parts.map(p=>p.version)).size===parts.length&&Number.isInteger(rest)&&rest>=0&&rest<=240
 const sessions=split?rows.reduce((sum,r)=>sum+2*(dayCount-1)+2*used.filter(l=>r.counts[l.id]>0).length,0):selected.length*dayCount*2
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn()}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false)}}
 async function save(){if(!valid)throw Error("Complete los modelos y horarios");const result=await api("campaigns/diagnostic-series",{day_count:dayCount,purpose,title:title.trim(),minimum_break_minutes:rest,distribution:split?rows.map(r=>({...r,counts:Object.fromEntries(used.map(l=>[l.id,r.counts[l.id]??0]))})):[],
 parts:parts.map(({i,version})=>({day_number:Math.floor(i/2)+1,part_number:i%2+1,exam_version_id:version,groups:groupsForPlan.map(g=>({group_id:g,scheduled_at:new Date(dateFor(i,g)).toISOString()}))}))});setReview(false);setStage(0);setCreated(true);setTitle("");setMessage("Serie creada con "+dayCount*2+" partes por alumno. No se han generado credenciales.")
 try{setDetail(await api("campaigns/diagnostic-series/"+result.id));await load();await onCreated()}catch{setMessage("Serie creada. Vuelve a abrir Series creadas para actualizar la lista. Evita duplicarla.")}}
 async function starter(source:Source,subject:Subject,day:number){
  const ids=await prepareExample(source,subject,visual,models,refreshModels)
  if(!ids)return
   if(day===splitDay)setPairs(old=>({...old,[subject.id+"-"+day*2]:ids[0],[subject.id+"-"+(day*2+1)]:ids[1]}))
   else setSlots(old=>old.map((s,i)=>Math.floor(i/2)===day?{...s,version:ids[i%2]}:s))
   setMessage(subject.name+" · Dos versiones técnicas seleccionadas. Comprueba los horarios.")
 }
 function assistance(sub:Subject,day:number){
  const count=compatible.filter(m=>m.subject_id===sub.id).length
  const examples=sources.filter(x=>x.subject===sub.code)
  if(count>=2)return null
  return <div key={sub.id}><p><strong>{sub.name}</strong> · {count?"Falta otra versión":"Sin versiones compatibles"}. {purpose==="simulation"?"Se necesitan dos versiones publicadas en simulación fiel.":"Se necesitan dos versiones en simulación fiel del nivel seleccionado."}</p>
   {purpose==="technical"&&examples.length>0&&[...gradeCodes].every(g=>g==="eso_2")?
   examples.map(x=><button type="button" key={x.id} onClick={()=>void act(()=>starter(x,sub,day))}>Preparar dos partes · {x.title}</button>):
   <small>Exámenes → Constructor de exámenes → Guardar modelo completo. {purpose==="simulation"?"Completa la revisión y publicación interna.":""}</small>}
  </div>
 }
 function modelSelect(sub:Subject|undefined,i:number,parallel=false){
  const key=sub?.id+"-"+i
  const options=compatible.filter(m=>m.subject_id===sub?.id)
  const value=parallel?pairs[key]:slots[i].version
  const other=parallel?pairs[sub?.id+"-"+(i^1)]:slots[i^1].version
  return <label key={key}>{parallel?sub?.name:"Modelo"}
   <select required disabled={!options.length} value={options.some(m=>m.version_id===value)?value:0}
    onChange={e=>{const version=Number(e.target.value);if(parallel)setPairs({...pairs,[key]:version});else updateSlot(i,{version})}}>
    <option value={0} disabled>{!sub?"Elige la materia de la jornada":options.length?"Selecciona modelo":"Sin versiones compatibles"}</option>
    {options.map(m=><option key={m.version_id} disabled={m.version_id===other} value={m.version_id}>{m.title} · v{m.version} · {m.duration_minutes} min · {m.code}</option>)}
   </select></label>
 }
 return <section hidden={view!=="plan"&&view!=="series"}><p role="status">{message}</p><div hidden={view!=="plan"}><p hidden={created||review}>{stage===3||advanced?"Usa la hora local del dispositivo. Comprueba la hora peninsular antes de confirmar.":"Una materia por jornada, con dos partes. Puedes combinar Inglés y Francés el mismo día."}</p>
 {created&&<div className="daily-tip">En las pruebas programadas, prepara las tarjetas y ajusta los tiempos individuales antes del reparto. <button onClick={next}>Preparar pruebas y adaptaciones</button><button onClick={()=>setCreated(false)}>Nuevo plan</button></div>}
 <form data-days={dayCount} className={"planning"+(advanced?"":" by-step")} hidden={created} noValidate onSubmit={e=>{e.preventDefault();if(busy||review)return;if(!advanced&&stage<3){if(!issues[stage])move(stage+1)}else if(valid)move(4)}}>
 {stage>0&&!review&&!advanced&&<small>{title} · {groups.filter(g=>groupsForPlan.includes(g.id)).map(g=>g.name).join(", ")}</small>}
 <div id="plan-progress" tabIndex={-1}>
 <strong aria-live="polite">{review?"Paso 5 de 5 · Confirmación":advanced?"Plan completo":"Paso "+(stage+1)+" de 5 · "+labels[stage]}</strong>
 {!advanced&&<progress aria-label="Progreso del plan" value={stage+1} max={5}/>}</div>
 <fieldset hidden={review} disabled={busy||review}><legend>Nueva serie de diagnóstico</legend><div className="plan-fields" hidden={!showing(0)}>
 <label>Título<input required placeholder="Ej. Diagnóstico de primavera" maxLength={160} value={title} onChange={e=>setTitle(e.target.value)}/></label>
 <label>Nivel educativo<select value={level} onChange={e=>{setLevel(e.target.value);setRows([]);setSelected([]);setOverrides({});clearVersions()}}><option value="">Todos los niveles del curso activo</option>{levels.map(l=><option key={l} value={l}>{gradeLabel(l)}</option>)}</select></label><label>Finalidad<select value={purpose} onChange={e=>{changePurpose(e.target.value as Purpose)}}><option value="simulation">Simulacro educativo</option><option value="technical">Ensayo técnico</option></select></label><p>{purposeLabel(purpose)}. {purpose==="simulation"?"Solo modelos publicados.":"No utilizar con alumnado."}</p>
 {purpose==="simulation"&&!available.length&&<aside><p>No hay versiones publicadas en simulación fiel. Los borradores de ejemplo se pueden preparar en un ensayo técnico.</p><button type="button" onClick={()=>changePurpose("technical")}>Usar ensayo técnico con datos ficticios</button></aside>}
 {purpose==="technical"&&<><label>Diseño de las nuevas partes de ejemplo de 2.º ESO<select value={visual} onChange={e=>setVisual(e.target.value)}><option value="modern">Moderno</option><option value="classic">Clásico · tipo Junta</option></select></label>
 {sourceError&&<p>No se pudieron consultar los ejemplos. Comprueba la conexión y vuelve a entrar.</p>}</>}
 <fieldset><legend>Grupos del curso activo</legend>{!visibleGroups.length&&<p>No hay grupos para este nivel. Comprueba el curso activo en Administración.</p>}{visibleGroups.map(g=><label key={g.id} className="role-option"><input type="checkbox" checked={selected.includes(g.id)} onChange={e=>{
 const ids=e.target.checked?[...selected,g.id]:selected.filter(id=>id!==g.id)
 setSelected(ids);setRows(ids.map(id=>rows.find(r=>r.group_id===id)??{group_id:id,total:groups.find(g=>g.id===id)!.capacity,counts:{}}))
 }}/>{g.name} · {g.capacity} puestos</label>)}</fieldset></div>
 <div hidden={!showing(1)}> <label>Número de jornadas<select value={dayCount} onChange={e=>{
  const n=Number(e.target.value)
  setDayCount(n)
  setDays(old=>old.map((v,i)=>i<n?v:""))
  setSlots(old=>old.map((v,i)=>i<n*2?v:{version:0,date:""}))
  setOverrides(old=>Object.fromEntries(Object.entries(old).filter(([key])=>Number(key.split(":")[0])<n*2)))
  setMessage("")
 }}>
 {[1,2,3].map(n=><option key={n} value={n}>{n===1?"1 jornada":n+" jornadas"} · {n*2} partes por alumno</option>)}
 </select></label>
</div>
 <div hidden={!showing(3)}> <label>Descanso orientativo (minutos)<input type="number" min={0} max={240} step={1} required value={rest} onChange={e=>setRest(Number(e.target.value))}/></label>
<p>Prevé tiempo adicional para quien lo necesite. El ajuste individual se guarda después de crear la serie, en la preparación de cada prueba, antes de repartir las tarjetas.</p></div>
  {Array.from({length:dayCount},(_,day)=><fieldset key={day} hidden={!showing(1)&&!showing(2)&&!showing(3)} className="day-models" style={{gridTemplateColumns:"repeat(auto-fit,minmax(min(100%,max(320px,45%)),1fr))"}}><legend>Jornada {day+1} {day===splitDay&&"· Idiomas simultáneos"}</legend>
 <div hidden={!showing(1)} style={{gridColumn:"1 / -1",minWidth:0}}>
 <label>Materia de la jornada {day+1}
 <select value={days[day]} required onChange={e=>changeDay(day,e.target.value)}>
 <option value="">Elige una materia</option>
 {subjectsForSeries.map(s=><option value={s.code} key={s.id} disabled={dayCodes.some((code,k)=>k!==day&&(code===s.code||code==="@parallel"&&langs.includes(s)))}>{s.name}</option>)}
 {langs.length>1&&<option value="@parallel" disabled={dayCodes.some((code,k)=>k!==day&&(code==="@parallel"||langs.some(l=>l.code===code)))}>Idiomas simultáneos · {langs.map(l=>l.name).join(" + ")}</option>}
 </select></label>
 {day===splitDay?<LanguageGrid rows={rows} change={next=>{setRows(next);setSelected(next.map(r=>r.group_id))}} groups={visibleGroups} langs={langs}/>:
 langs.length>1&&!split&&!dayCodes.some((code,k)=>k!==day&&langs.some(l=>l.code===code))&&(!days[day]||langs.some(l=>l.code===days[day]))&&
 <button type="button" onClick={()=>changeDay(day,"@parallel")}>Repartir la clase por idiomas · {langs.map(l=>l.name).join(" + ")}</button>}
 </div>
 <div hidden={!showing(2)} style={{gridColumn:"1 / -1"}}><strong>{day===splitDay?"Idiomas simultáneos":subjectAt(day)?.name}</strong>
 {day===splitDay?(used.length?used.map(l=>assistance(l,day)):<p>Indica las plazas de cada idioma en el reparto para elegir sus modelos.</p>):subjectAt(day)&&assistance(subjectAt(day)!,day)}
 </div>
 {[day*2,day*2+1].map(i=><section key={i} hidden={!showing(2)&&!showing(3)}><h4>Parte {i%2+1}{!advanced&&stage===3?" · "+(day===splitDay?"Idiomas":subjectAt(day)?.name??""):""}</h4>
 <div hidden={!showing(2)}>{day===splitDay?used.map(l=>modelSelect(l,i,true)):modelSelect(subjectAt(day),i)}</div><div hidden={!showing(3)}>
 <label>Horario común<input type="datetime-local" value={slots[i].date} onChange={e=>updateSlot(i,{date:e.target.value})}/></label><details><summary>Horarios específicos por grupo</summary>{groups.filter(g=>groupsForPlan.includes(g.id)).map(g=><label key={g.id}>{g.name}<input type="datetime-local" value={overrides[i+":"+g.id]??""} onChange={e=>setOverrides(old=>{const next={...old};if(e.target.value)next[i+":"+g.id]=e.target.value;else delete next[i+":"+g.id];return next})}/></label>)}</details></div></section>)}</fieldset>)}
 <p role="status">{advanced?issues.find(Boolean)||"Todo preparado para revisar.":issues[stage]||""}</p>
 {!advanced&&issues.slice(0,stage).some(Boolean)&&<button type="button" onClick={()=>move(issues.findIndex(Boolean))}>Revisar paso pendiente · {issues.find(Boolean)}</button>}
 <div className="plan-buttons">{!advanced&&stage>0&&<button type="button" onClick={()=>move(stage-1)}>Anterior</button>}
 {!advanced&&stage<3?<button disabled={!!issues[stage]||busy}>Siguiente · {labels[stage+1]}</button>:<button disabled={!valid||busy}>Revisar las {dayCount*2} partes</button>}</div></fieldset>
  {review&&<article><h4>Confirmar planificación · {title}</h4><p>Horarios en hora peninsular. Comprueba cada grupo y reserva los apoyos antes del reparto.</p><p>{purposeLabel(purpose)}</p><p>{sessions} convocatorias en borrador. Descanso orientativo: {rest} minutos.</p>{split&&<p>Al crear la serie se fija el censo y el orden de plazas. Revisa el reparto antes de continuar.</p>}
 {parts.map(({i,subject,model})=><div key={model?.version_id}><strong>Jornada {Math.floor(i/2)+1} · Parte {i%2+1} · {(subject??subjectAt(Math.floor(i/2)))?.name} {model?.title}</strong>{groups.filter(g=>groupsForPlan.includes(g.id)&&(!subject||rows.some(r=>r.group_id===g.id&&r.counts[subject.id]>0))).map(g=><p key={g.id}>{g.name} {split&&"· "+(subject?rows.find(r=>r.group_id===g.id)?.counts[subject.id]:rows.find(r=>r.group_id===g.id)?.total)+" plazas"} · {new Date(dateFor(i,g.id)).toLocaleString("es-ES",{timeZone:"Europe/Madrid"})}</p>)}</div>)}<button type="button" disabled={busy} onClick={()=>void act(save)}>Crear serie</button> <button type="button" disabled={busy} onClick={()=>move(3)}>Modificar</button></article>}</form>
 </div><div hidden={view!=="series"}><h3>Series creadas</h3><p>Consulta las jornadas de cada serie, el censo y las entregas por grupo.</p>{!items.length&&<p>No hay series en el listado. Para crear una, elige «Planificar jornadas».</p>}<button disabled={busy} onClick={()=>void act(load)}>Actualizar listado</button>{items.map(item=><article key={item.id}><strong>{item.title}</strong><p>{item.part_count} modelos · {item.convocation_count} convocatorias</p><button disabled={busy} onClick={()=>void act(async()=>setDetail(await api("campaigns/diagnostic-series/"+item.id)))}>Ver planificación</button></article>)}
 {detail&&<section><h4>{detail.series.title}</h4><p>Descanso orientativo: {detail.series.minimum_break_minutes} minutos</p><button disabled={busy} onClick={()=>void act(async()=>setDetail(await api("campaigns/diagnostic-series/"+detail.series.id)))}>Actualizar seguimiento</button>{detail.parts.map(part=><article key={part.campaign_id}><h5>Jornada {part.day_number} · Parte {part.part_number} · {part.subject_name}</h5><p>{part.model_title} · {part.duration_minutes} minutos</p><table><thead><tr><th>Grupo</th><th>Convocatoria</th><th>Horario peninsular</th><th>Estado</th><th>Censo</th><th>Credenciales</th><th>Entregas</th></tr></thead><tbody>{part.convocations.map(c=><tr key={c.id}><td>{c.group_name}</td><td>SIM-{c.id}</td><td>{new Date(c.scheduled_at).toLocaleString("es-ES",{timeZone:"Europe/Madrid"})}</td><td>{status[c.status]??c.status}<p>{purposeLabel(c.purpose)}</p></td><td>{c.roster_count}</td><td>{c.participant_count}</td><td>{c.submitted_count}</td></tr>)}</tbody></table></article>)}<SeriesRoster key={detail.series.id} seriesId={detail.series.id} groups={(detail.parts.find(p=>p.convocations.length===Math.max(...detail.parts.map(x=>x.convocations.length)))?.convocations??[]).map(c=>({id:c.group_id,name:c.group_name}))}/><p>Prepare credenciales y asigne profesorado desde Convocatorias.</p><button onClick={()=>setDetail(null)}>Cerrar detalle</button></section>}</div></section>
}
export default function Campaigns({next,advanced=false}:{advanced?:boolean;next:()=>void}){
 const [staffMode,setStaffMode]=useState(false)
 const [examples,setExamples]=useState<Source[]>([])
 const [ready,setReady]=useState(false)
 const [failed,setFailed]=useState(false)
 useEffect(()=>{api("session-plans/sources").then(d=>setExamples(d.sources)).catch(()=>setFailed(true))},[])
 async function refreshModels(){
  const list=(await api("exam-models")).models.filter((m:Model)=>m.evaluation_mode&&m.duration_minutes)
  setModels(list)
  return list
 }
 async function sample(source:Source){
  const sub=subjects.find(s=>s.id===subject)
  if(!sub||purpose!=="technical")return
  const ids=await prepareExample(source,sub,"modern",models,refreshModels)
  if(ids){setVersion(ids[0]);setMessage("Ejemplo preparado. Elige la parte en Modelo y versión.")}
 }
 const [view,setView]=useState("plan")
 const views=[["plan","Planificar jornadas"],["single","Convocar un modelo"],["series","Series creadas"],["sessions","Convocatorias por modelo"]]
 const [groups,setGroups]=useState<Group[]>([]),[subjects,setSubjects]=useState<Subject[]>([]),[models,setModels]=useState<Model[]>([]),[campaigns,setCampaigns]=useState<Campaign[]>([]),[detail,setDetail]=useState<Detail|null>(null),[title,setTitle]=useState(""),[subject,setSubject]=useState(0),[version,setVersion]=useState(0),[dates,setDates]=useState<Record<number,string>>({}),[commonDate,setCommonDate]=useState(localDate),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[offset,setOffset]=useState(0),[confirm,setConfirm]=useState(false);
 const [purpose,setPurpose]=useState<Purpose>("simulation");
 const eligible=models.filter(m=>purpose==="technical"||m.publication_status==="published");
 const choices=eligible.filter(m=>m.subject_id===subject)
 const samples=examples.filter(x=>x.subject===subjects.find(s=>s.id===subject)?.code)
 const chosen=eligible.find(m=>m.version_id===version),selected=groups.filter(g=>Object.prototype.hasOwnProperty.call(dates,g.id));
 async function load(start=0){const d=await api("campaigns?limit=25&offset="+start);setCampaigns(d.campaigns);setOffset(start)}
 useEffect(()=>{Promise.all([api("convocations/catalog"),api("exam-models"),api("campaigns?limit=25")]).then(([c,m,l])=>{setGroups(c.groups);setSubjects(c.subjects);setModels(m.models.filter((x:Model)=>x.evaluation_mode&&x.duration_minutes));setCampaigns(l.campaigns);setReady(true)}).catch(e=>setMessage(e.message))},[]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn()}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false)}}
 function toggle(id:number,checked:boolean){setDates(d=>{const n={...d};if(checked)n[id]=commonDate;else delete n[id];return n})}
 async function save(){if(!chosen||!title.trim()||!selected.length||selected.some(g=>!dates[g.id]))throw Error("Complete título, modelo, grupos y horarios");const result=await api("campaigns",{purpose,title:title.trim(),exam_version_id:version,groups:selected.map(g=>({group_id:g.id,scheduled_at:new Date(dates[g.id]).toISOString()}))});setConfirm(false);setTitle("");setDates({});await load();setDetail(await api("campaigns/"+result.id));setMessage("Campaña creada. Convocatorias generadas: "+result.convocation_ids.length+". Consulta «Convocatorias por modelo».")}
 if(!ready)return <div><h2>Programar simulacro</h2><p role="status">{message||"Consultando modelos y grupos…"}</p></div>
 return <div><h2>Programar simulacro</h2>
 <div role="group" aria-label="Gestión de campañas" style={{display:"flex",gap:8,flexWrap:"wrap",marginBottom:16}}>
 {views.map(([key,label])=><button type="button" key={key} aria-pressed={view===key} style={view===key?{background:"var(--accent)",color:"var(--panel)"}:{background:"var(--panel)",color:"var(--accent)",border:"1px solid var(--line)"}} onClick={()=>setView(key)}>{label}</button>)}
 </div>
 <DiagnosticPlanner advanced={advanced} next={next} view={view} refreshModels={refreshModels} groups={groups} subjects={subjects} models={models} onCreated={()=>load()}/>{message&&(view==="single"||view==="sessions")&&<p role="status">{message}</p>}
 <div hidden={view!=="single"}><h3>Convocar un modelo</h3><p>Programa una única prueba para uno o varios grupos. Por ejemplo, solo la primera parte de Matemáticas. Todos los grupos usan el mismo modelo, duración, modo y política de escucha. Puedes elegir un horario por grupo.</p>
 {models.some(m=>m.publication_status==="published")&&<label className="role-option"><input type="checkbox" disabled={busy||confirm} checked={staffMode} onChange={e=>setStaffMode(e.target.checked)}/>Asignar responsables ahora · modelo publicado y horario común</label>}
 {staffMode?<Plan next={next}/>:<form onSubmit={e=>{e.preventDefault();setConfirm(true)}}><fieldset disabled={busy||confirm}><legend>Prueba individual por grupos</legend><label>Finalidad<select value={purpose} onChange={e=>{setPurpose(e.target.value as Purpose);setVersion(0);setMessage("")}}><option value="simulation">Simulacro educativo</option><option value="technical">Ensayo técnico</option></select></label><p>{purposeLabel(purpose)}. {purpose==="simulation"?"Solo modelos publicados.":"No utilizar con alumnado."}</p><label>Título<input required maxLength={160} value={title} onChange={e=>setTitle(e.target.value)}/></label>
 <label>Materia<select required value={subject} onChange={e=>{setSubject(Number(e.target.value));setVersion(0);setMessage("")}}><option value={0} disabled>Seleccione</option>{subjects.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
 {purpose==="simulation"&&(!eligible.length||subject>0&&!choices.length)&&<aside>
 <p>{eligible.length?"Esta materia aún no tiene versiones publicadas.":"Todavía no hay versiones publicadas."} Para usar un examen con alumnado, revisa y publica su versión en el constructor. Para practicar con los ejemplos, usa datos ficticios.</p>
 <button type="button" onClick={()=>{setPurpose("technical");setVersion(0);setMessage("")}}>Usar ensayo técnico con datos ficticios</button></aside>}
 {purpose==="technical"&&subject>0&&!choices.length&&<aside>
 <p>{failed?"No se pudieron cargar los ejemplos. Vuelve a entrar para reintentar.":samples.length?"Prepara las dos partes de ejemplo de 2.º ESO y elige una para esta prueba.":"Guarda una versión en el constructor para esta materia."}</p>
 {samples.map(x=><button type="button" key={x.id} onClick={()=>void act(()=>sample(x))}>Preparar ejemplo · {x.title}</button>)}</aside>}
 <label>Modelo y versión<select disabled={!choices.length} required value={version} onChange={e=>setVersion(Number(e.target.value))}><option value={0} disabled>{!subject?"Elige primero una materia":choices.length?"Selecciona un modelo":"Sin versiones disponibles"}</option>{choices.map(m=><option key={m.version_id} value={m.version_id}>{m.code} · {m.title} · v{m.version}</option>)}</select></label>
 {chosen&&<article><h3>Condiciones comunes</h3><p>{modeLabel(chosen.evaluation_mode??"")} · {chosen.duration_minutes} minutos · {chosen.question_count} preguntas</p><p>Audio: {chosen.listening_mode==="collective"?"Colectivo":chosen.listening_mode==="individual"?"Individual":"No configurado"}</p></article>}
 <label>Horario inicial común (hora local del dispositivo)<input required type="datetime-local" value={commonDate} onChange={e=>setCommonDate(e.target.value)}/></label>
 <button type="button" disabled={!commonDate||!groups.length} onClick={()=>setDates(Object.fromEntries(groups.map(g=>[g.id,commonDate])))}>Seleccionar todos los grupos</button> <button type="button" onClick={()=>setDates({})}>Deseleccionar todos</button> <button type="button" disabled={!selected.length||!commonDate} onClick={()=>setDates(Object.fromEntries(selected.map(g=>[g.id,commonDate])))}>Aplicar horario común</button>
 <fieldset><legend>Grupos del curso activo</legend>{groups.map(g=><div key={g.id}><label className="role-option"><input type="checkbox" checked={Object.prototype.hasOwnProperty.call(dates,g.id)} onChange={e=>toggle(g.id,e.target.checked)}/>{g.name} · {g.capacity} plazas</label>{Object.prototype.hasOwnProperty.call(dates,g.id)&&<label>Horario de {g.name}<input required type="datetime-local" value={dates[g.id]} onChange={e=>setDates(d=>({...d,[g.id]:e.target.value}))}/></label>}</div>)}</fieldset>
 <p>{selected.length} grupos · {selected.reduce((sum,g)=>sum+g.capacity,0)} plazas máximas. Compruebe el nivel educativo de los grupos seleccionados.</p><button disabled={busy||!chosen||!selected.length}>Revisar campaña</button></fieldset>
 {confirm&&<article><h3>Confirmar creación</h3><p>{purposeLabel(purpose)}</p><p>{title} · {chosen?.title} · {chosen?.duration_minutes} minutos</p><p>Se generarán {selected.length} convocatorias en borrador, sin abrir pruebas ni crear credenciales.</p>{selected.map(g=><p key={g.id}>{g.name} · {new Date(dates[g.id]).toLocaleString("es-ES",{timeZone:"Europe/Madrid"})} (hora peninsular)</p>)}<button type="button" disabled={busy} onClick={()=>void act(save)}>Crear campaña</button> <button type="button" disabled={busy} onClick={()=>setConfirm(false)}>Volver</button></article>}</form>}
 </div><div hidden={view!=="sessions"}><h3>Convocatorias por modelo</h3><p>Aquí aparecen las pruebas sueltas y cada parte de las series. Abre un modelo para consultar los horarios y el estado de cada grupo.</p>{!campaigns.length&&<p>No hay convocatorias en esta página.</p>}{campaigns.map(c=><article key={c.id}><h4>{c.title}</h4><p>{c.subject_name} · {modeLabel(c.mode)} · {c.duration_minutes} minutos</p><p>{c.model_title} · {c.group_count} grupos</p><button disabled={busy} onClick={()=>void act(async()=>setDetail(await api("campaigns/"+c.id)))}>Ver convocatorias</button></article>)}<button disabled={busy||offset===0} onClick={()=>void act(()=>load(Math.max(0,offset-25)))}>Anterior</button> <button disabled={busy||campaigns.length<25} onClick={()=>void act(()=>load(offset+25))}>Siguiente</button>
 {detail&&<section><h3>{detail.campaign.title}</h3><p>{modeLabel(detail.campaign.mode)} · {detail.campaign.duration_minutes} minutos</p><table><thead><tr><th>Grupo</th><th>Convocatoria</th><th>Horario peninsular</th><th>Estado</th></tr></thead><tbody>{detail.convocations.map(c=><tr key={c.id}><td>{c.group_name}</td><td>SIM-{c.id}</td><td>{new Date(c.scheduled_at).toLocaleString("es-ES",{timeZone:"Europe/Madrid"})}</td><td>{status[c.status]??c.status}<p>{purposeLabel(c.purpose)}</p></td></tr>)}</tbody></table><p>Prepare las tarjetas y asigne aplicadores y correctores desde Convocatorias.</p><button onClick={()=>setDetail(null)}>Cerrar detalle</button></section>}</div></div>
}
