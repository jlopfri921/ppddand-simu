import {useEffect,useState} from "react";
import Supervision from "./Supervision";
type Participant={position:number;username:string;distributed:boolean;custom_duration_minutes:number|null;assigned_minutes:number};
type Applicator={id:number;idea_id:string};
type Entry={id:number;title:string;group_name:string;subject_name:string;status:string;created_by:number;scheduled_at?:string;duration_minutes?:number;};
async function request(path:string,method="GET",body?:unknown){
 const r=await fetch("/api/teacher/convocations"+path,{method,headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 if(!r.ok){const d=await r.json().catch(()=>({}));throw Error(typeof d.detail==="string"?d.detail:"Operación no disponible ("+r.status+")")}
 return r;
}
export function Preparation({cid,capacity,owner}:{cid:number;capacity:number;owner:boolean}){
 const [rows,setRows]=useState<Participant[]>([]),[teachers,setTeachers]=useState<Applicator[]>([]),[assigned,setAssigned]=useState<number[]>([]),[count,setCount]=useState(capacity),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[loaded,setLoaded]=useState(false),[confirm,setConfirm]=useState(false);
 const [selectedPositions,setSelectedPositions]=useState<number[]>([]),[customMinutes,setCustomMinutes]=useState("45"),[adaptedOnly,setAdaptedOnly]=useState(false);
 async function load(){const p=await (await request("/"+cid+"/participants")).json();setRows(p.participants);setSelectedPositions([]);setAssigned(p.applicator_ids);if(owner){const t=await (await request("/applicators")).json();setTeachers(t.teachers)}setLoaded(true)}
 useEffect(()=>{let active=true;load().catch(e=>{if(active)setMessage(e.message)});return()=>{active=false}},[cid,owner]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn();setMessage("Operación completada")}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false);setConfirm(false)}}
 async function generate(){const r=await request("/"+cid+"/credentials","POST",{count});if(!r.headers.get("content-type")?.includes("application/pdf"))throw Error("Respuesta PDF no válida");const blob=await r.blob();const url=URL.createObjectURL(blob);const a=document.createElement("a");a.href=url;a.download="SIM-"+cid+"-tarjetas.pdf";document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000);await load()}
 async function downloadDistribution(){const r=await request("/"+cid+"/distribution-sheet");if(!r.headers.get("content-type")?.includes("application/pdf"))throw Error("Respuesta PDF no válida");const url=URL.createObjectURL(await r.blob());const a=document.createElement("a");a.href=url;a.download="SIM-"+cid+"-reparto.pdf";document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),30000)}
 const delivered=rows.filter(p=>p.distributed).length;
 const adapted=rows.filter(p=>p.custom_duration_minutes!==null);
 const visible=rows.filter(p=>!adaptedOnly||p.custom_duration_minutes!==null);
 async function assignTime(reset=false){await request("/"+cid+"/timing","PUT",{positions:selectedPositions,custom_minutes:reset?null:Number(customMinutes)});await load()}
 return <div><h4>Preparación · SIM-{cid}</h4><p role="status">{message}</p>{!loaded?<p>Consultando convocatoria…</p>:<>
 {owner&&<><fieldset disabled={busy}><legend>Profesorado aplicador asignado</legend>{teachers.length===0&&<p>No hay aplicadores activos.</p>}{teachers.map(t=><label key={t.id} className="role-option"><input type="checkbox" checked={assigned.includes(t.id)} onChange={e=>setAssigned(e.target.checked?[...assigned,t.id]:assigned.filter(x=>x!==t.id))}/>{t.idea_id}</label>)}<button type="button" disabled={busy} onClick={()=>void act(async()=>{await request("/"+cid+"/applicators","PUT",{teacher_ids:assigned});await load()})}>Guardar asignaciones</button></fieldset>
 <label>Número de tarjetas<input type="number" min={1} max={capacity} value={count} onChange={e=>setCount(Number(e.target.value))}/></label>
 <p>Genere las plazas, configure los tiempos y regenere el PDF definitivo antes del reparto, conservando el número de participantes. Destruya las tarjetas anteriores: las claves se invalidan al regenerar.</p><button disabled={busy||delivered>0||(adapted.length>0&&count!==rows.length)||count<1||count>capacity||!Number.isInteger(count)} onClick={()=>setConfirm(true)}>{rows.length?"Regenerar y descargar PDF":"Generar y descargar PDF"}</button>
 {confirm&&<><p>Confirme la generación de {count} tarjetas. Las anteriores dejarán de ser válidas.</p><button disabled={busy} onClick={()=>void act(generate)}>Confirmar</button> <button disabled={busy} onClick={()=>setConfirm(false)}>Cancelar</button></>}</>}
 <h4>Adaptaciones temporales: {adapted.length}/{rows.length}</h4>
 {rows.length>0&&<fieldset disabled={busy}><legend>Asignar tiempo antes del reparto</legend>
 <label><input type="checkbox" checked={adaptedOnly} onChange={e=>{setAdaptedOnly(e.target.checked);setSelectedPositions([])}}/>Mostrar solo adaptaciones</label>
 <button type="button" onClick={()=>setSelectedPositions(visible.filter(p=>!p.distributed).map(p=>p.position))}>Seleccionar visibles sin repartir</button>
 <button type="button" onClick={()=>setSelectedPositions([])}>Deseleccionar</button>
 <table><thead><tr><th>Seleccionar</th><th>Participante</th><th>Tiempo asignado</th><th>Reparto</th></tr></thead><tbody>
 {visible.map(p=><tr key={p.position}><td><input type="checkbox" aria-label={"Seleccionar "+p.username} disabled={p.distributed} checked={selectedPositions.includes(p.position)} onChange={e=>setSelectedPositions(old=>e.target.checked?[...old,p.position]:old.filter(x=>x!==p.position))}/></td><td>{p.username}</td><td>{p.assigned_minutes} min{p.custom_duration_minutes!==null&&" · Personalizado"}</td><td>{p.distributed?"Repartida":"Pendiente"}</td></tr>)}
 </tbody></table>
 <label>Duración personalizada (minutos)<input type="number" min={5} max={240} step={1} value={customMinutes} onChange={e=>setCustomMinutes(e.target.value)}/></label>
 <button type="button" disabled={!selectedPositions.length||!Number.isInteger(Number(customMinutes))||Number(customMinutes)<5||Number(customMinutes)>240} onClick={()=>void act(()=>assignTime())}>Asignar tiempo ({selectedPositions.length})</button>
 <button type="button" disabled={!selectedPositions.length} onClick={()=>void act(()=>assignTime(true))}>Restablecer tiempo ordinario</button>
 <p>Compruebe los tiempos antes de repartir las tarjetas. Los cambios se guardan en el servidor.</p>
 </fieldset>}
 <h4>Reparto de tarjetas: {delivered}/{rows.length}</h4><button type="button" disabled={busy||!rows.length} onClick={()=>void act(downloadDistribution)}>Descargar listado privado del aplicador (PDF)</button><p>No vincule los códigos con nombres reales.</p>
 {rows.map(p=><label key={p.position} className="role-option"><input type="checkbox" disabled={busy} checked={p.distributed} onChange={e=>{const distributed=e.target.checked;void act(async()=>{await request("/"+cid+"/participants/"+p.position+"/distributed","PUT",{distributed});await load()})}}/>{p.username} · {p.assigned_minutes} min {p.custom_duration_minutes!==null?"(personalizado) ":""}· {p.distributed?"Repartida":"Pendiente"}</label>)}
 {!rows.length&&<p>No hay tarjetas generadas.</p>}<button disabled={busy} onClick={()=>void act(load)}>Actualizar</button>
 </>}</div>
}
export function ApplicatorDashboard(){
 const [items,setItems]=useState<Entry[]>([]),[selected,setSelected]=useState<number|null>(null),[message,setMessage]=useState(""),[busy,setBusy]=useState(false),[loaded,setLoaded]=useState(false),[filter,setFilter]=useState("active");
 async function load(){const d=await (await request("?assigned_only=true")).json();setItems(d.convocations);setSelected(old=>d.convocations.some((c:Entry)=>c.id===old)?old:null);setLoaded(true)}
 useEffect(()=>{void load().catch(e=>setMessage(e.message))},[]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn()}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false)}}
 const available=items.filter(c=>["draft","open","closed"].includes(c.status));
 const visible=available.filter(c=>filter==="all"||(filter==="active"?c.status!=="closed":c.status===filter));
 const labels:Record<string,string>={draft:"Pendiente de aplicación",open:"En curso",closed:"Finalizada"};
 return <section aria-label="Mis pruebas"><h2>Mis pruebas asignadas</h2><p>Prepare el reparto, abra la prueba y supervise su realización. No introduzca nombres reales del alumnado.</p><p role="status">{message}</p><button disabled={busy} onClick={()=>void act(load)}>Actualizar mis pruebas</button><p>Pendientes: {available.filter(c=>c.status==="draft").length} · En curso: {available.filter(c=>c.status==="open").length} · Finalizadas: {available.filter(c=>c.status==="closed").length}</p><label>Estado de mis pruebas<select value={filter} onChange={e=>{setFilter(e.target.value);setSelected(null)}}><option value="active">Pendientes y en curso</option><option value="draft">Pendientes</option><option value="open">En curso</option><option value="closed">Finalizadas</option><option value="all">Todas</option></select></label>{!loaded&&!message&&<p>Consultando convocatorias…</p>}{visible.map(c=><article key={c.id}><h3>{c.title}</h3><p><strong>{labels[c.status]}</strong> · {c.group_name} · {c.subject_name}</p>{c.scheduled_at&&<p>Fecha prevista: {new Date(c.scheduled_at).toLocaleString("es-ES")}{c.duration_minutes? " · "+c.duration_minutes+" min":""}</p>}{c.status!=="closed"&&<button disabled={busy} onClick={()=>{if(window.confirm(c.status==="draft"?"¿Abrir la prueba e iniciar el tiempo?":"¿Cerrar la prueba?"))void act(async()=>{await request("/"+c.id+"/"+(c.status==="draft"?"open":"close"),"POST",{});setSelected(null);await load();setMessage("Estado actualizado")})}}>{c.status==="draft"?"Abrir prueba":"Cerrar prueba"}</button>}{c.status!=="draft"&&<><button aria-expanded={selected===c.id} disabled={busy} onClick={()=>setSelected(selected===c.id?null:c.id)}>Supervisión</button>{selected===c.id&&<Supervision key={c.id} cid={c.id}/>}</>}{c.status==="draft"&&<><button aria-expanded={selected===c.id} disabled={busy} onClick={()=>setSelected(selected===c.id?null:c.id)}>{selected===c.id?"Cerrar reparto":"Consultar reparto"}</button>{selected===c.id&&<Preparation key={c.id} cid={c.id} capacity={33} owner={false}/>}</>}</article>)}{loaded&&!visible.length&&<p>No hay pruebas en el estado seleccionado.</p>}<p>Supervisión por actividad reciente; no implica presencia física.</p></section>
}
