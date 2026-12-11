import {useEffect,useState} from "react";
type Teacher={id:number;idea_id:string};
type Entry={id:number;title:string;group_name:string;subject_name:string};
type Item={question_id:string;status:string;score:number|null;max_score:number};
type Participant={position:number;submitted:boolean;finish_reason:string|null;items:Item[];score:number|null;max_score:number|null};
type Result={corrected:boolean;corrector_ids:number[];participants:Participant[]};
const labels:Record<string,string>={correct:"Correcta",incorrect:"Incorrecta",omitted:"Omitida",pending:"Pendiente"};
async function api(path:string,method="GET",body?:unknown){
 const r=await fetch("/api/teacher/"+path,{method,headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Operación no disponible ("+r.status+")");return d;
}
export function CorrectorAssignment({cid}:{cid:number}){
 const [teachers,setTeachers]=useState<Teacher[]>([]),[assigned,setAssigned]=useState<number[]>([]),[busy,setBusy]=useState(false),[loaded,setLoaded]=useState(false),[message,setMessage]=useState("");
 useEffect(()=>{let active=true;Promise.all([api("correctors"),api("convocations/"+cid+"/correctors")]).then(([t,a])=>{if(active){setTeachers(t.teachers);setAssigned(a.teacher_ids);setLoaded(true)}}).catch(e=>{if(active)setMessage(e.message)});return()=>{active=false}},[cid]);
 async function save(){setBusy(true);setMessage("");try{await api("convocations/"+cid+"/correctors","PUT",{teacher_ids:assigned});setMessage("Asignaciones guardadas")}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false)}}
 return <div><h4>Asignación de correctores</h4><p role="status">{message}</p>{loaded&&<><fieldset disabled={busy}><legend>Correctores autorizados</legend>{teachers.map(t=><label key={t.id} className="role-option"><input type="checkbox" checked={assigned.includes(t.id)} onChange={e=>setAssigned(e.target.checked?[...assigned,t.id]:assigned.filter(x=>x!==t.id))}/>{t.idea_id}</label>)}{assigned.filter(id=>!teachers.some(t=>t.id===id)).map(id=><label key={id} className="role-option"><input type="checkbox" checked onChange={()=>setAssigned(assigned.filter(x=>x!==id))}/>Asignación no activa ({id}): retirar antes de guardar</label>)}{!teachers.length&&<p>No hay correctores activos.</p>}</fieldset><button disabled={busy||assigned.length>20} onClick={()=>void save()}>Guardar correctores</button></>}</div>
}
export function CorrectionPanel({cid}:{cid:number}){
 const [data,setData]=useState<Result|null>(null),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[filter,setFilter]=useState("all"),[position,setPosition]=useState<number|null>(null);
 async function load(){setData(await api("convocations/"+cid+"/correction"))}
 useEffect(()=>{let active=true;api("convocations/"+cid+"/correction").then(d=>{if(active)setData(d)}).catch(e=>{if(active)setMessage(e.message)});return()=>{active=false}},[cid]);
 async function act(run=false){setBusy(true);setMessage("");try{if(run)await api("convocations/"+cid+"/correction/run","POST",{});await load();setMessage(run?"Corrección automática completada":"Resultados actualizados")}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false)}}
 const completed=data?.participants.filter(p=>p.score!==null)??[];
 const selected=data?.participants.find(p=>p.position===position);
 return <div><h3>Corrección · SIM-{cid}</h3><p role="status">{message}</p><p>Resultados de entrenamiento, no calificaciones oficiales.</p><button disabled={busy} onClick={()=>void act()}>Actualizar</button>{data&&<>{!data.corrected&&<button disabled={busy} onClick={()=>{if(window.confirm("¿Ejecutar la corrección automática de esta convocatoria cerrada?"))void act(true)}}>Ejecutar corrección automática</button>}<p>Entregadas: {data.participants.filter(p=>p.submitted).length}/{data.participants.length} · Corregidas: {completed.length} · Sin realizar: {data.participants.filter(p=>!p.submitted).length}</p><label>Filtrar<select value={filter} onChange={e=>setFilter(e.target.value)}><option value="all">Todos</option><option value="done">Corregidos</option><option value="pending">Pendientes</option><option value="absent">Sin realizar</option></select></label><div style={{overflowX:"auto"}}><table><thead><tr><th>Plaza</th><th>Aciertos</th><th>Errores</th><th>Omisiones</th><th>Puntos</th><th>Detalle</th></tr></thead><tbody>{data.participants.filter(p=>filter==="all"||(filter==="done"?p.score!==null:filter==="pending"?p.submitted&&p.score===null:!p.submitted)).map(p=><tr key={p.position}><td>{String(p.position).padStart(2,"0")}</td><td>{p.items.length?p.items.filter(i=>i.status==="correct").length:"—"}</td><td>{p.items.length?p.items.filter(i=>i.status==="incorrect").length:"—"}</td><td>{p.items.length?p.items.filter(i=>i.status==="omitted").length:"—"}</td><td>{!p.submitted?"Sin realizar":p.score===null?"Pendiente":p.score+" / "+p.max_score}</td><td><button disabled={!p.items.length} onClick={()=>setPosition(p.position)}>Ver ítems</button></td></tr>)}</tbody></table></div>{selected&&<article><h4>Plaza {selected.position}</h4>{selected.items.map(i=><p key={i.question_id}>{i.question_id} · {labels[i.status]??i.status} · {i.score===null?"Pendiente":i.score+" / "+i.max_score}</p>)}<button onClick={()=>setPosition(null)}>Cerrar detalle</button></article>}</>}</div>
}
export default function CorrectionDashboard(){
 const [items,setItems]=useState<Entry[]>([]),[selected,setSelected]=useState<number|null>(null),[message,setMessage]=useState("");
 async function load(){try{setItems((await api("correction/convocations")).convocations);setMessage("")}catch(e){setMessage(e instanceof Error?e.message:"Error")}}
 useEffect(()=>{void load()},[]);
 return <div><h2>Escritorio de corrección</h2><p role="status">{message}</p><button onClick={()=>void load()}>Actualizar convocatorias</button>{!items.length&&<p>No hay convocatorias cerradas disponibles.</p>}{items.map(c=><article key={c.id}><h3>{c.title}</h3><p>{c.group_name} · {c.subject_name}</p><button onClick={()=>setSelected(selected===c.id?null:c.id)}>{selected===c.id?"Cerrar corrección":"Abrir corrección"}</button>{selected===c.id&&<CorrectionPanel key={c.id} cid={c.id}/>}</article>)}</div>
}
