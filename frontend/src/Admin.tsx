import {useEffect,useState} from "react";
import AdminTeachers from "./AdminTeachers";
type Institution={name:string;code:string;locality:string;province:string;contact_email:string;ordinary_capacity:number;administrative_capacity:number};
type Year={id:number;start_year:number;active:boolean};
type Subject={id:number;code:string;name:string;language:string|null;active:boolean};
type Group={id:number;year_id:number;name:string;capacity:number;capacity_reason:string|null;exceptional_authorized:boolean};
type Config={institution:Institution;years:Year[];subjects:Subject[];groups:Group[]};
async function api(path:string,method="GET",body?:unknown){
 const r=await fetch("/api/admin"+path,{method,headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 if(!r.ok){const d=await r.json().catch(()=>({}));throw Error(typeof d?.detail==="string"?d.detail:"Operación no disponible ("+r.status+")")}
 return r.json();
}
export default function Admin(){
 const [configured,setConfigured]=useState<boolean|null>(null);
 const [data,setData]=useState<Config|null>(null);
 const [password,setPassword]=useState("");
 const [message,setMessage]=useState("");
 const [busy,setBusy]=useState(false);
 const [year,setYear]=useState(new Date().getFullYear());
 const [subject,setSubject]=useState({code:"",name:"",language:""});
 const [group,setGroup]=useState({year_id:0,name:"",capacity:30,capacity_reason:""});
 const [policy,setPolicy]=useState({ordinary_capacity:30,administrative_capacity:33});
 const [editing,setEditing]=useState<{id:number;capacity:number;capacity_reason:string}|null>(null);
 async function load(){const d:Config=await api("/institution");setData(d);setPolicy({ordinary_capacity:d.institution.ordinary_capacity,administrative_capacity:d.institution.administrative_capacity});setGroup(g=>({...g,capacity:g.name?g.capacity:d.institution.ordinary_capacity,year_id:g.year_id||d.years.find(y=>y.active)?.id||d.years[0]?.id||0}))}
 useEffect(()=>{api("/status").then(s=>{setConfigured(s.configured);if(s.configured)load().catch(()=>{})}).catch(e=>setMessage(e.message))},[]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn();setMessage("Operación completada")}catch(e){setMessage(e instanceof Error?e.message:"Error inesperado")}finally{setBusy(false)}}
 return <div className="admin"><h2>Administración institucional</h2><p role="status">{message}</p>
 {configured===null?<p>Comprobando instalación…</p>:!configured?<article><h3>Primera instalación pendiente</h3><p>Un responsable autorizado debe ejecutar el asistente de consola y configurar la recuperación antes de acceder.</p><pre>docker compose exec backend python bootstrap.py</pre><pre>docker compose exec backend python recovery.py enroll</pre><button onClick={()=>location.reload()}>Volver a comprobar</button></article>:!data?<form onSubmit={e=>{e.preventDefault();void act(async()=>{await api("/login","POST",{username:"admin",password});setPassword("");await load()})}}><label>Usuario<input value="admin" readOnly autoComplete="username"/></label><label>Contraseña<input type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)}/></label><button disabled={busy}>Acceder</button><p>Recuperación exclusivamente desde la consola autorizada.</p></form>:<>
 <button disabled={busy} onClick={()=>void act(async()=>{await api("/logout","POST");setData(null)})}>Cerrar sesión</button>
 <form onSubmit={e=>{e.preventDefault();void act(async()=>{await api("/institution","PUT",data.institution);await load()})}}><h3>Centro educativo</h3>{([["name","Nombre"],["code","Código"],["locality","Localidad"],["province","Provincia"],["contact_email","Correo de contacto"]] as [keyof Institution,string][]).map(([k,l])=><label key={k}>{l}<input required={k==="name"} value={data.institution[k]} onChange={e=>setData({...data,institution:{...data.institution,[k]:e.target.value}})}/></label>)}<button disabled={busy}>Guardar centro</button></form>
 <form onSubmit={e=>{e.preventDefault();void act(async()=>{await api("/institution/years","POST",{start_year:year});await load()})}}><h3>Cursos académicos</h3><label>Año inicial<input type="number" min={2000} max={2200} value={year} onChange={e=>setYear(Number(e.target.value))}/></label><button disabled={busy}>Añadir curso</button>{data.years.map(y=><p key={y.id}>{y.start_year}/{y.start_year+1} {y.active?"· Activo":<button type="button" disabled={busy} onClick={()=>void act(async()=>{await api("/institution/years/"+y.id+"/activate","PUT");await load()})}>Activar</button>}</p>)}</form>
 <form onSubmit={e=>{e.preventDefault();void act(async()=>{await api("/institution/subjects","POST",{...subject,language:subject.language||null});setSubject({code:"",name:"",language:""});await load()})}}><h3>Materias e idiomas</h3>{data.subjects.map(s=><p key={s.id}>{s.code} · {s.name} {s.language&&"("+s.language+")"}</p>)}<label>Código<input required pattern="[A-Z][A-Z0-9_]{1,23}" value={subject.code} onChange={e=>setSubject({...subject,code:e.target.value.toUpperCase()})}/></label><label>Nombre<input required value={subject.name} onChange={e=>setSubject({...subject,name:e.target.value})}/></label><label>Idioma (opcional, p. ej. de)<input value={subject.language} onChange={e=>setSubject({...subject,language:e.target.value})}/></label><button disabled={busy}>Añadir materia o idioma</button></form>
 <form onSubmit={e=>{e.preventDefault();void act(async()=>{await api("/institution/capacity-policy","PUT",policy);await load()})}}><h3>Política de capacidad</h3>
 <label>Capacidad ordinaria<input type="number" min={1} step={1} required value={policy.ordinary_capacity} onChange={e=>setPolicy({...policy,ordinary_capacity:Number(e.target.value)})}/></label>
 <label>Capacidad administrativa<input type="number" min={policy.ordinary_capacity} step={1} required value={policy.administrative_capacity} onChange={e=>setPolicy({...policy,administrative_capacity:Number(e.target.value)})}/></label>
 <p>Por encima del umbral administrativo se exige fuerza mayor o singularidad. Configuración de simulación, no autorización educativa oficial.</p>
 <button disabled={busy}>Guardar política</button></form>
 <form onSubmit={e=>{e.preventDefault();void act(async()=>{await api("/institution/groups","POST",{...group,capacity_reason:group.capacity>data.institution.administrative_capacity?group.capacity_reason:null});setGroup(g=>({...g,name:"",capacity_reason:""}));await load()})}}> <h3>Grupos ficticios</h3><label>Curso<select required value={group.year_id} onChange={e=>setGroup({...group,year_id:Number(e.target.value)})}><option value={0} disabled>Seleccione</option>{data.years.map(y=><option key={y.id} value={y.id}>{y.start_year}/{y.start_year+1}</option>)}</select></label><label>Grupo<input required placeholder="2.º ESO A" value={group.name} onChange={e=>setGroup({...group,name:e.target.value})}/></label><label>Capacidad<input type="number" min={1} step={1} required value={group.capacity} onChange={e=>setGroup({...group,capacity:Number(e.target.value)})}/></label><p>{group.capacity<=data.institution.ordinary_capacity?"Capacidad ordinaria":group.capacity<=data.institution.administrative_capacity?"Ampliación administrativa":"Capacidad excepcional"}</p>
 {group.capacity>data.institution.administrative_capacity&&<label>Motivo excepcional<select required value={group.capacity_reason} onChange={e=>setGroup({...group,capacity_reason:e.target.value})}><option value="">Seleccione</option><option value="force_majeure">Fuerza mayor</option><option value="singularity">Singularidad</option></select></label>}
 <button disabled={busy||!group.year_id}>Crear grupo</button></form>
 <h3>Capacidad autorizada por grupo</h3>
 {data.groups.map(g=><p key={g.id}>{g.name} · {g.capacity} plazas · {g.capacity<=data.institution.ordinary_capacity?"Ordinaria":g.capacity<=data.institution.administrative_capacity?"Administrativa":g.capacity_reason==="force_majeure"?"Fuerza mayor":"Singularidad"} <button type="button" disabled={busy} onClick={()=>setEditing({id:g.id,capacity:g.capacity,capacity_reason:g.capacity_reason||""})}>Editar capacidad</button></p>)}
 {editing&&<form onSubmit={e=>{e.preventDefault();const edit=editing;void act(async()=>{await api("/institution/groups/"+edit.id+"/capacity","PUT",{capacity:edit.capacity,capacity_reason:edit.capacity>data.institution.administrative_capacity?edit.capacity_reason:null});setEditing(null);await load()})}}>
 <h4>Modificar capacidad del grupo {data.groups.find(g=>g.id===editing.id)?.name}</h4>
 <label>Capacidad<input type="number" min={1} step={1} required value={editing.capacity} onChange={e=>setEditing({...editing,capacity:Number(e.target.value)})}/></label>
 {editing.capacity>data.institution.administrative_capacity&&<label>Motivo excepcional<select required value={editing.capacity_reason} onChange={e=>setEditing({...editing,capacity_reason:e.target.value})}><option value="">Seleccione</option><option value="force_majeure">Fuerza mayor</option><option value="singularity">Singularidad</option></select></label>}
 <button disabled={busy}>Autorizar capacidad</button><button type="button" disabled={busy} onClick={()=>setEditing(null)}>Cancelar</button></form>}
 <AdminTeachers/>
 </>}</div>
}
