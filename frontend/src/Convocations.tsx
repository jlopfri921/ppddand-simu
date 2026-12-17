import {matchesScope} from "./taskFilters";
import {gradeOptions} from "./educationGrades";
import {useEffect,useState} from "react";
import {Preparation} from "./Preparation";
import ExamSelector from "./ExamSelector";
import AudioDownloads from "./AudioDownloads";
import {CorrectorAssignment,CorrectionPanel} from "./Correction";
type Group={id:number;name:string;capacity:number;start_year:number};
type Subject={id:number;code:string;name:string};
type Purpose="technical"|"simulation";
type Draft={purpose:Purpose;group_id:number;subject_id:number;title:string;part:string;scheduled_at:string;duration_minutes:number};
type Convocation=Draft&{series_id?:number;day_number?:number;part_number?:number;card_count:number;seat_count?:number;visual_template?:VisualTemplate;id:number;status:string;group_name:string;subject_name:string;created_by:number;exam_version_id:number|null;campaign_id:number|null;academic_start_year?:number;grade_code?:string|null};
type Catalog={groups:Group[];subjects:Subject[];defaults?:{default_duration_minutes:number;default_visual_template:VisualTemplate}};
async function api(path="",method="GET",body?:unknown){
 const r=await fetch("/api/teacher/convocations"+path,{method,headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Revise los campos o los permisos ("+r.status+")");return d;
}
type VisualTemplate="classic"|"modern";
function TemplatePicker({cid,current,onSaved,disabled}:{cid:number;current:VisualTemplate;onSaved:()=>Promise<void>;disabled:boolean}){
 const [selected,setSelected]=useState<VisualTemplate>(current),[saving,setSaving]=useState(false),[message,setMessage]=useState("");
 useEffect(()=>{setSelected(current)},[current]);
 async function save(){setSaving(true);setMessage("");try{await api("/"+cid+"/visual-template","PUT",{visual_template:selected});await onSaved();setMessage("Plantilla guardada")}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setSaving(false)}}
 return <fieldset disabled={disabled||saving}><legend>Plantilla visual de la prueba</legend><p>Seleccione el diseño antes de abrir la convocatoria. No cambia las preguntas ni las puntuaciones.</p><div style={{display:"flex",flexWrap:"wrap",gap:12}}>{(["classic","modern"] as const).map(t=><label key={t} style={{flex:"1 1 200px",display:"block",border:"1px solid currentColor",padding:12,borderRadius:t==="classic"?2:12}}><input type="radio" name={"template-"+cid} checked={selected===t} onChange={()=>setSelected(t)}/> {t==="classic"?"Clásica (referencia visual)":"Moderna (interfaz actual)"}<svg aria-hidden="true" viewBox="0 0 220 110" width="100%" style={{display:"block",maxWidth:320,marginTop:8}}><rect width="220" height="110" fill="#eef1f4"/><rect width="220" height="18" fill={t==="classic"?"#354955":"#172b42"}/><text x="8" y="12" fontSize="7" fill="white">SIMULADOR · Centro educativo</text><rect x="10" y="24" width="200" height="5" rx="2" fill="#cbd5e1"/><rect x="10" y="24" width="65" height="5" rx="2" fill="#397b9e"/>{t==="classic"?<rect x="20" y="36" width="180" height="58" fill="white"/>:<><rect x="8" y="36" width="94" height="58" rx="6" fill="white"/><rect x="108" y="36" width="104" height="58" rx="6" fill="white"/></>}<text x="28" y="48" fontSize="8" fill="#245779">Pregunta 1</text><rect x="28" y="55" width="60" height="22" fill="#dbe3eb"/>{[0,1,2].map(i=><g key={i}><circle cx="120" cy={55+i*9} r="2.5" stroke="#64748b" fill="none"/><rect x="127" y={54+i*9} width="56" height="2" fill="#94a3b8"/></g>)}<text x="110" y="104" fontSize="8" fill="#354955" textAnchor="middle">00:29:45</text></svg><small>Vista orientativa; no representa una prueba real.</small></label>)}</div><button type="button" disabled={selected===current||saving} onClick={()=>void save()}>Guardar plantilla</button><p role="status">{message}</p></fieldset>
}
function localDate(iso:string){const d=new Date(iso);return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16)}
const initial=(duration=60):Draft=>({purpose:"simulation",group_id:0,subject_id:0,title:"",part:"Parte 1",scheduled_at:localDate(new Date().toISOString()),duration_minutes:duration});
export default function Convocations({userId,initialStatus,...context}:{userId:number;initialStatus?:string;academicYear?:string;setAcademicYear?:(value:string)=>void;grade?:string;setGrade?:(value:string)=>void}){
 const [status,setStatus]=useState(initialStatus==="open"||initialStatus==="draft"?initialStatus:"")
 const [expanded,setExpanded]=useState<number|null>(null)
 const [query,setQuery]=useState("")
 const [showForm,setShowForm]=useState(false)
 const normalize=(text:string)=>text.normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim()
 const [localYear,setLocalYear]=useState("all"),[localGrade,setLocalGrade]=useState("");
 const academicYear=context.academicYear??localYear,setAcademicYear=context.setAcademicYear??setLocalYear,grade=context.grade??localGrade,setGrade=context.setGrade??setLocalGrade;
 const [preparing,setPreparing]=useState<number|null>(null);
 const [selecting,setSelecting]=useState<number|null>(null);
 const [assigning,setAssigning]=useState<number|null>(null),[correcting,setCorrecting]=useState<number|null>(null);
 const [catalog,setCatalog]=useState<Catalog|null>(null),[items,setItems]=useState<Convocation[]>([]),[draft,setDraft]=useState<Draft>(()=>initial()),[editing,setEditing]=useState<number|null>(null),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[confirmCancel,setConfirmCancel]=useState<number|null>(null);
 async function load(initialize=false){const [c,l]=await Promise.all([api("/catalog"),api()]);setCatalog(c);setItems(l.convocations);if(initialize)setDraft(initial(c.defaults?.default_duration_minutes))}
 useEffect(()=>{load(true).catch(e=>setMessage(e.message))},[]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn();setMessage("Operación completada")}catch(e){setMessage(e instanceof Error?e.message:"Error inesperado");requestAnimationFrame(()=>document.querySelector<HTMLElement>(".sessions-page [role=status]")?.scrollIntoView({block:"center"}))}finally{setBusy(false)}}
 function reset(){setShowForm(false);setEditing(null);setDraft(initial(catalog?.defaults?.default_duration_minutes))}
 function edit(c:Convocation){setShowForm(true);requestAnimationFrame(()=>document.getElementById("session-form")?.focus());setEditing(c.id);setDraft({purpose:c.purpose??"technical",group_id:c.group_id,subject_id:c.subject_id,title:c.title,part:c.part,scheduled_at:localDate(c.scheduled_at),duration_minutes:c.duration_minutes})}
 const ownItems=items.filter(c=>c.created_by===userId);
 const years=Array.from(new Set([...ownItems.flatMap(c=>Number.isInteger(c.academic_start_year)?[c.academic_start_year as number]:[]),...(catalog?.groups??[]).map(g=>g.start_year)])).sort((a,b)=>b-a);
 function clearFilters(){setStatus("");setQuery("");setAcademicYear("all");setGrade("")}
 const visibleItems=ownItems.filter(c=>matchesScope(c,{academicYear,grade})&&(!status||c.status===status)&&normalize([c.title,c.group_name,c.subject_name,c.part,"SIM-"+c.id].join(" ")).includes(normalize(query)));
 return <div className="sessions-page">
 <div className="sessions-header"><h2>Gestión de convocatorias</h2>
 <small>Solo datos ficticios. No incluyas identificadores reales.</small>
 {catalog&&!showForm&&<button onClick={()=>setShowForm(true)}>+ Nueva convocatoria</button>}</div>
 <p role="status">{message}</p>
 {!catalog?<p>Cargando catálogo…</p>:showForm&&<form id="session-form" tabIndex={-1} onSubmit={e=>{e.preventDefault();void act(async()=>{const payload={...draft,scheduled_at:new Date(draft.scheduled_at).toISOString()};await api(editing===null?"":"/"+editing,editing===null?"POST":"PUT",payload);reset();clearFilters();await load()})}}>
 <h3>{editing===null?"Nueva convocatoria":"Editar convocatoria "+editing}</h3>
 {!catalog.groups.length&&<p>No hay grupos en el curso activo. Solicite su configuración a administración.</p>}
 <label>Finalidad<select value={draft.purpose} onChange={e=>setDraft({...draft,purpose:e.target.value as Purpose})}><option value="simulation">Simulacro educativo (modelo publicado)</option><option value="technical">Ensayo técnico (solo datos ficticios)</option></select></label><p>{draft.purpose==="simulation"?"Requiere publicación vigente y revisión de contenidos.":"No utilizar con alumnado ni incorporar a informes diagnósticos."}</p>
 <label>Grupo<select required value={draft.group_id} onChange={e=>setDraft({...draft,group_id:Number(e.target.value)})}><option value={0} disabled>Seleccione grupo</option>{catalog.groups.map(g=><option key={g.id} value={g.id}>{g.name} · {g.start_year}-{g.start_year+1} · {g.capacity} plazas</option>)}</select></label>
 <label>Materia<select required value={draft.subject_id} onChange={e=>setDraft({...draft,subject_id:Number(e.target.value)})}><option value={0} disabled>Seleccione materia</option>{catalog.subjects.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
 <label>Título<input required maxLength={160} value={draft.title} onChange={e=>setDraft({...draft,title:e.target.value})}/></label>
 <label>Parte<input required maxLength={80} value={draft.part} onChange={e=>setDraft({...draft,part:e.target.value})}/></label>
 <label>Fecha y hora local del dispositivo<input required type="datetime-local" value={draft.scheduled_at} onChange={e=>setDraft({...draft,scheduled_at:e.target.value})}/></label>
 <label>Duración (minutos)<input required type="number" min={5} max={240} value={draft.duration_minutes} onChange={e=>setDraft({...draft,duration_minutes:Number(e.target.value)})}/></label>
 <button disabled={busy||!draft.group_id||!draft.subject_id}>Guardar borrador</button> <button type="button" disabled={busy} onClick={reset}>{editing===null?"Cancelar":"Descartar cambios"}</button></form>}
 <h3>Mis convocatorias ({visibleItems.length})</h3>
 <div className="session-filters">
 <label>Buscar<input type="search" placeholder="Título, grupo o materia" value={query} onChange={e=>setQuery(e.target.value)}/></label>
 <label>Estado<select aria-label="Estado de convocatoria" value={status} onChange={e=>setStatus(e.target.value)}>
 <option value="">Todos los estados</option><option value="draft">Por preparar</option><option value="open">En curso</option><option value="closed">Cerradas</option><option value="cancelled">Canceladas</option></select></label>
 <label>Curso académico<select aria-label="Filtrar convocatorias por curso académico" value={academicYear} onChange={e=>{setAcademicYear(e.target.value);setPreparing(null);setSelecting(null);setAssigning(null);setCorrecting(null)}}><option value="all">Todos los cursos</option>{years.map(y=><option key={y} value={String(y)}>{y}-{y+1}</option>)}</select></label><label>Nivel educativo<select value={grade} onChange={e=>{setGrade(e.target.value);setPreparing(null);setSelecting(null);setAssigning(null);setCorrecting(null)}}><option value="">Todos los niveles</option>{gradeOptions.map(({code,label})=><option key={code} value={code}>{label}</option>)}</select></label><button disabled={busy} onClick={()=>void act(load)}>Actualizar</button>
 <button onClick={clearFilters}>Quitar filtros</button></div>
 {catalog&&!visibleItems.length&&<p>{ownItems.length?"No hay convocatorias con estos filtros.":"Todavía no has creado convocatorias."}</p>}
 <div className="session-list">
 {visibleItems.map(c=>{
 const peer=c.series_id?ownItems.find(x=>x.series_id===c.series_id&&x.group_id===c.group_id&&x.subject_id===c.subject_id&&x.day_number===c.day_number&&x.part_number!==c.part_number):undefined
 const missing=peer?[c,peer].filter(x=>!x.card_count).sort((a,b)=>a.part_number!-b.part_number!):[]
 const blocked=c.part_number===2&&(!peer||peer.status==="cancelled"||!peer.card_count||peer.status==="draft")
 const shown=expanded===c.id||(expanded===null&&visibleItems.length===1)
 return <article key={c.id}>
 <div className="session-row">
 <div><h4>{c.title}</h4><small>{c.group_name} · {c.subject_name} · {c.part} · SIM-{c.id}{!!c.seat_count&&" · "+c.seat_count+" plazas"}</small></div>
 <time dateTime={c.scheduled_at}>{new Date(c.scheduled_at).toLocaleString("es-ES",{timeZone:"Europe/Madrid",dateStyle:"short",timeStyle:"short"})} · {c.duration_minutes} min</time>
 <strong data-status={c.status}>{c.status==="draft"?"Por preparar":c.status==="open"?"En curso":c.status==="closed"?"Cerrada":"Cancelada"}</strong>
 <button aria-expanded={shown} aria-controls={"session-"+c.id} onClick={()=>setExpanded(shown?-1:c.id)}>{shown?"Ocultar":"Gestionar"}<span className="session-id"> SIM-{c.id}</span></button>
 </div>
 {c.series_id&&c.status==="draft"&&<aside style={{padding:"10px 14px",borderLeft:"4px solid "+(blocked||missing.length?"#d18a14":"var(--accent)")}}>
 <strong>Jornada {c.day_number} · {c.subject_name} · {c.group_name}</strong>
 {!peer||peer.status==="cancelled"?<p>Falta la otra parte o se ha cancelado. Revisa la serie.</p>:<>
 <div>{[c,peer].sort((a,b)=>a.part_number!-b.part_number!).map(x=>"Parte "+x.part_number+" (SIM-"+x.id+") · "+(x.card_count?x.card_count+" tarjetas":"Sin tarjetas")).join("  /  ")}</div>
 {missing.length>0&&<div>Faltan tarjetas de {missing.map(x=>"la parte "+x.part_number).join(" y ")}.</div>}
 {blocked&&<div>Para abrir la parte 2, prepara y abre primero la parte 1 (SIM-{peer.id}).</div>}
 {missing.length>0&&<button type="button" disabled={busy} onClick={()=>{setExpanded(c.id);setPreparing(c.id);requestAnimationFrame(()=>document.getElementById("cards-"+c.id)?.scrollIntoView({block:"center"}))}}>Preparar tarjetas de la jornada</button>}
 </>}
 </aside>}
 <div id={"session-"+c.id} hidden={!shown}>{shown&&<>
 {c.academic_start_year&&<p>Curso {c.academic_start_year}-{c.academic_start_year+1}</p>}
 <p><strong>{c.purpose==="simulation"?"SIMULACRO EDUCATIVO · NO OFICIAL":"ENSAYO TÉCNICO · SOLO DATOS FICTICIOS"}</strong></p><p>{new Date(c.scheduled_at).toLocaleString("es-ES",{timeZone:"Europe/Madrid"})} (hora peninsular) · {c.duration_minutes} minutos</p><p>{c.status==="draft"?"Borrador":c.status==="open"?"Abierta":c.status==="closed"?"Cerrada":"Cancelada"} · {c.exam_version_id?"Modelo vinculado":"Sin modelo"} · Plantilla: {c.visual_template==="classic"?"Clásica":"Moderna"}</p>{c.status!=="cancelled"&&c.exam_version_id&&<AudioDownloads key={c.id+"-"+c.exam_version_id} cid={c.id}/>} {c.status!=="cancelled"&&<><button onClick={()=>setAssigning(assigning===c.id?null:c.id)}>Asignar correctores</button>{assigning===c.id&&<CorrectorAssignment key={c.id} cid={c.id}/>}</>}{c.status==="closed"&&<><button onClick={()=>setCorrecting(correcting===c.id?null:c.id)}>Corrección</button>{correcting===c.id&&<CorrectionPanel key={c.id} cid={c.id}/>}</>}{(c.status==="draft"||c.status==="open")&&<button disabled={busy} onClick={()=>{void act(async()=>{if(c.status==="open"){const d=await await api("/"+c.id+"/supervision");const rows=d.participants??[];const pending=rows.filter((p:any)=>!p.submitted&&!p.absent);const active=pending.filter((p:any)=>p.started);const paused=pending.filter((p:any)=>p.paused_at);const reserved=pending.filter((p:any)=>p.resume_remaining_seconds!==null&&p.resume_remaining_seconds!==undefined);const late=(d.late_admissions??[]).filter((a:any)=>!a.consumed_at&&!a.revoked_at);if(paused.length||reserved.length||late.length)throw Error("Antes de cerrar, resuelva las suspensiones, reconexiones y autorizaciones tardías pendientes.");if(!window.confirm("Resumen previo al cierre: "+rows.filter((p:any)=>p.submitted).length+" finalizados, "+active.length+" iniciados sin entrega, "+(pending.length-active.length)+" sin iniciar y "+rows.filter((p:any)=>p.absent).length+" ausentes. El cierre es definitivo e invalida las sesiones. ¿Continuar?"))return;}else{
 const data=await api("/"+c.id+"/participants")
 if(!data.participants.length){setPreparing(c.id);window.alert("Genera las tarjetas de esta parte antes de abrir la prueba.");return}
 if(blocked){await load();window.alert("Revisa la parte 1 antes de abrir la parte 2. Se ha actualizado el listado.");return}
 if(!window.confirm((peer&&!peer.card_count?"La otra parte aún no tiene tarjetas. ":"")+"¿Abrir la prueba y permitir el acceso según su modalidad temporal?"))return
 }await api("/"+c.id+"/"+(c.status==="draft"?"open":"close"),"POST",{});setPreparing(null);setSelecting(null);await load()})}}>{c.status==="draft"?"Abrir prueba":"Cerrar prueba"}</button>}{c.status==="draft"&&<><TemplatePicker key={c.id} cid={c.id} current={c.visual_template??"modern"} onSaved={load} disabled={busy}/>{c.campaign_id?<p>Campaña {c.campaign_id}: condiciones comunes bloqueadas.</p>:<><button disabled={busy} onClick={()=>edit(c)}>Editar</button> <button disabled={busy} onClick={()=>setSelecting(selecting===c.id?null:c.id)}>{selecting===c.id?"Cerrar modelos":"Seleccionar modelo"}</button>{selecting===c.id&&<ExamSelector key={c.id} cid={c.id} subjectId={c.subject_id} current={c.exam_version_id} onSaved={load}/>}</>} <button disabled={busy} onClick={()=>setPreparing(preparing===c.id?null:c.id)}>{preparing===c.id?"Cerrar preparación":"Preparar tarjetas y aplicadores"}</button>{preparing===c.id&&<Preparation key={c.id} cid={c.id} pairPending={peer&&peer.status!=="cancelled"?missing.length:0} practice={!!c.series_id&&c.purpose==="technical"} onCards={async id=>{await load();if(id){clearFilters();setQuery("SIM-"+id);setExpanded(id);setPreparing(id);setMessage("Ensayo independiente SIM-"+id+" creado en borrador. Revisa aplicadores y tiempos antes de abrirlo.")}}} fixedCount={c.seat_count} capacity={c.seat_count||catalog?.groups.find(g=>g.id===c.group_id)?.capacity||33} owner={true}/>} <button disabled={busy} onClick={()=>setConfirmCancel(c.id)}>Cancelar convocatoria</button>{confirmCancel===c.id&&<><p>Esta operación cancela el borrador y no puede deshacerse.</p><button disabled={busy} onClick={()=>void act(async()=>{await api("/"+c.id+"/cancel","POST",{});setConfirmCancel(null);if(editing===c.id)reset();await load()})}>Confirmar cancelación</button> <button onClick={()=>setConfirmCancel(null)}>Volver</button></>}</>}</>}</div></article>})}
 </div>
 {(showForm||expanded!==null&&expanded>0||visibleItems.length===1)&&<p>Editar los datos del borrador desvincula el modelo. Abrir una convocatoria permite el acceso. En inicio individual, cada participante comienza su tiempo al identificarse.</p>}</div>
}
