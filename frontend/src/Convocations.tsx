import {useEffect,useState} from "react";
import {Preparation} from "./Preparation";
import ExamSelector from "./ExamSelector";
import AudioDownloads from "./AudioDownloads";
import {CorrectorAssignment,CorrectionPanel} from "./Correction";
type Group={id:number;name:string;capacity:number;start_year:number};
type Subject={id:number;code:string;name:string};
type Purpose="technical"|"simulation";
type Draft={purpose:Purpose;group_id:number;subject_id:number;title:string;part:string;scheduled_at:string;duration_minutes:number};
type Convocation=Draft&{id:number;status:string;group_name:string;subject_name:string;created_by:number;exam_version_id:number|null;campaign_id:number|null};
type Catalog={groups:Group[];subjects:Subject[]};
async function api(path="",method="GET",body?:unknown){
 const r=await fetch("/api/teacher/convocations"+path,{method,headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Revise los campos o los permisos ("+r.status+")");return d;
}
function localDate(iso:string){const d=new Date(iso);return new Date(d.getTime()-d.getTimezoneOffset()*60000).toISOString().slice(0,16)}
const initial=():Draft=>({purpose:"simulation",group_id:0,subject_id:0,title:"",part:"Parte 1",scheduled_at:localDate(new Date().toISOString()),duration_minutes:60});
export default function Convocations({userId}:{userId:number}){
 const [preparing,setPreparing]=useState<number|null>(null);
 const [selecting,setSelecting]=useState<number|null>(null);
 const [assigning,setAssigning]=useState<number|null>(null),[correcting,setCorrecting]=useState<number|null>(null);
 const [catalog,setCatalog]=useState<Catalog|null>(null),[items,setItems]=useState<Convocation[]>([]),[draft,setDraft]=useState<Draft>(initial),[editing,setEditing]=useState<number|null>(null),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[confirmCancel,setConfirmCancel]=useState<number|null>(null);
 async function load(){const [c,l]=await Promise.all([api("/catalog"),api()]);setCatalog(c);setItems(l.convocations)}
 useEffect(()=>{load().catch(e=>setMessage(e.message))},[]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn();setMessage("Operación completada")}catch(e){setMessage(e instanceof Error?e.message:"Error inesperado")}finally{setBusy(false)}}
 function reset(){setEditing(null);setDraft(initial())}
 function edit(c:Convocation){setEditing(c.id);setDraft({purpose:c.purpose??"technical",group_id:c.group_id,subject_id:c.subject_id,title:c.title,part:c.part,scheduled_at:localDate(c.scheduled_at),duration_minutes:c.duration_minutes})}
 return <div><h2>Gestión de convocatorias</h2><p>Solo simulacros con alumnado ficticio. No incluya nombres ni identificadores reales.</p><p role="status">{message}</p>
 {!catalog?<p>Cargando catálogo…</p>:<form onSubmit={e=>{e.preventDefault();void act(async()=>{const payload={...draft,scheduled_at:new Date(draft.scheduled_at).toISOString()};await api(editing===null?"":"/"+editing,editing===null?"POST":"PUT",payload);reset();await load()})}}>
 <h3>{editing===null?"Nueva convocatoria":"Editar convocatoria "+editing}</h3>
 {!catalog.groups.length&&<p>No hay grupos en el curso activo. Solicite su configuración a administración.</p>}
 <label>Finalidad<select value={draft.purpose} onChange={e=>setDraft({...draft,purpose:e.target.value as Purpose})}><option value="simulation">Simulacro educativo (modelo publicado)</option><option value="technical">Ensayo técnico (solo datos ficticios)</option></select></label><p>{draft.purpose==="simulation"?"Requiere publicación vigente y revisión de contenidos.":"No utilizar con alumnado ni incorporar a informes diagnósticos."}</p>
 <label>Grupo<select required value={draft.group_id} onChange={e=>setDraft({...draft,group_id:Number(e.target.value)})}><option value={0} disabled>Seleccione grupo</option>{catalog.groups.map(g=><option key={g.id} value={g.id}>{g.name} · {g.start_year}/{g.start_year+1} · {g.capacity} plazas</option>)}</select></label>
 <label>Materia<select required value={draft.subject_id} onChange={e=>setDraft({...draft,subject_id:Number(e.target.value)})}><option value={0} disabled>Seleccione materia</option>{catalog.subjects.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label>
 <label>Título<input required maxLength={160} value={draft.title} onChange={e=>setDraft({...draft,title:e.target.value})}/></label>
 <label>Parte<input required maxLength={80} value={draft.part} onChange={e=>setDraft({...draft,part:e.target.value})}/></label>
 <label>Fecha y hora local del dispositivo<input required type="datetime-local" value={draft.scheduled_at} onChange={e=>setDraft({...draft,scheduled_at:e.target.value})}/></label>
 <label>Duración (minutos)<input required type="number" min={5} max={240} value={draft.duration_minutes} onChange={e=>setDraft({...draft,duration_minutes:Number(e.target.value)})}/></label>
 <button disabled={busy||!draft.group_id||!draft.subject_id}>Guardar borrador</button> {editing!==null&&<button type="button" disabled={busy} onClick={reset}>Descartar cambios</button>}</form>}
 <h3>Mis convocatorias ({items.length})</h3><button disabled={busy} onClick={()=>void act(load)}>Actualizar</button>
 {items.filter(c=>c.created_by===userId).map(c=><article key={c.id}><h4>{c.title}</h4><p>{c.group_name} · {c.subject_name} · {c.part}</p><p><strong>{c.purpose==="simulation"?"SIMULACRO EDUCATIVO · NO OFICIAL":"ENSAYO TÉCNICO · SOLO DATOS FICTICIOS"}</strong></p><p>{new Date(c.scheduled_at).toLocaleString("es-ES",{timeZone:"Europe/Madrid"})} (hora peninsular) · {c.duration_minutes} minutos</p><p>{c.status==="draft"?"Borrador":c.status==="open"?"Abierta":c.status==="closed"?"Cerrada":"Cancelada"} · {c.exam_version_id?"Modelo vinculado":"Sin modelo"}</p>{c.status!=="cancelled"&&c.exam_version_id&&<AudioDownloads key={c.id+"-"+c.exam_version_id} cid={c.id}/>} {c.status!=="cancelled"&&<><button onClick={()=>setAssigning(assigning===c.id?null:c.id)}>Asignar correctores</button>{assigning===c.id&&<CorrectorAssignment key={c.id} cid={c.id}/>}</>}{c.status==="closed"&&<><button onClick={()=>setCorrecting(correcting===c.id?null:c.id)}>Corrección</button>{correcting===c.id&&<CorrectionPanel key={c.id} cid={c.id}/>}</>}{(c.status==="draft"||c.status==="open")&&<button disabled={busy} onClick={()=>{if(window.confirm(c.status==="draft"?"¿Abrir la prueba y permitir el acceso del alumnado según su modalidad temporal?":"¿Cerrar e invalidar las sesiones?"))void act(async()=>{await api("/"+c.id+"/"+(c.status==="draft"?"open":"close"),"POST",{});setPreparing(null);setSelecting(null);await load()})}}>{c.status==="draft"?"Abrir prueba":"Cerrar prueba"}</button>}{c.status==="draft"&&<>{c.campaign_id?<p>Campaña {c.campaign_id}: condiciones comunes bloqueadas.</p>:<><button disabled={busy} onClick={()=>edit(c)}>Editar</button> <button disabled={busy} onClick={()=>setSelecting(selecting===c.id?null:c.id)}>{selecting===c.id?"Cerrar modelos":"Seleccionar modelo"}</button>{selecting===c.id&&<ExamSelector key={c.id} cid={c.id} subjectId={c.subject_id} current={c.exam_version_id} onSaved={load}/>}</>} <button disabled={busy} onClick={()=>setPreparing(preparing===c.id?null:c.id)}>{preparing===c.id?"Cerrar preparación":"Preparar tarjetas y aplicadores"}</button>{preparing===c.id&&<Preparation key={c.id} cid={c.id} capacity={catalog?.groups.find(g=>g.id===c.group_id)?.capacity??33} owner={true}/>} <button disabled={busy} onClick={()=>setConfirmCancel(c.id)}>Cancelar convocatoria</button>{confirmCancel===c.id&&<><p>Esta operación cancela el borrador y no puede deshacerse.</p><button disabled={busy} onClick={()=>void act(async()=>{await api("/"+c.id+"/cancel","POST",{});setConfirmCancel(null);if(editing===c.id)reset();await load()})}>Confirmar cancelación</button> <button onClick={()=>setConfirmCancel(null)}>Volver</button></>}</>}</article>)}
 <p>Editar los datos del borrador desvincula el modelo. Abrir una convocatoria permite el acceso. En inicio individual, cada participante comienza su tiempo al identificarse.</p></div>
}
