import {useEffect,useState} from "react";
import AdminTeachers from "./AdminTeachers";
type Institution={name:string;code:string;locality:string;province:string;contact_email:string};
type Year={id:number;start_year:number;active:boolean};
type Subject={id:number;code:string;name:string;language:string|null;active:boolean};
type Group={id:number;year_id:number;name:string;capacity:number};
type Config={institution:Institution;years:Year[];subjects:Subject[];groups:Group[]};
async function api(path:string,method="GET",body?:unknown){
 const r=await fetch("/api/admin"+path,{method,headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 if(!r.ok){const d=await r.json().catch(()=>({}));throw Error(typeof d.detail==="string"?d.detail:"Operación no disponible ("+r.status+")")}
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
 const [group,setGroup]=useState({year_id:0,name:"",capacity:33});
 async function load(){const d:Config=await api("/institution");setData(d);setGroup(g=>({...g,year_id:g.year_id||d.years.find(y=>y.active)?.id||d.years[0]?.id||0}))}
 useEffect(()=>{api("/status").then(s=>{setConfigured(s.configured);if(s.configured)load().catch(()=>{})}).catch(e=>setMessage(e.message))},[]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn();setMessage("Operación completada")}catch(e){setMessage(e instanceof Error?e.message:"Error inesperado")}finally{setBusy(false)}}
 return <div className="admin"><h2>Administración institucional</h2><p role="status">{message}</p>
 {configured===null?<p>Comprobando instalación…</p>:!configured?<article><h3>Primera instalación pendiente</h3><p>Un responsable autorizado debe ejecutar el asistente de consola y configurar la recuperación antes de acceder.</p><pre>docker compose exec backend python bootstrap.py</pre><pre>docker compose exec backend python recovery.py enroll</pre><button onClick={()=>location.reload()}>Volver a comprobar</button></article>:!data?<form onSubmit={e=>{e.preventDefault();void act(async()=>{await api("/login","POST",{username:"admin",password});setPassword("");await load()})}}><label>Usuario<input value="admin" readOnly autoComplete="username"/></label><label>Contraseña<input type="password" autoComplete="current-password" required value={password} onChange={e=>setPassword(e.target.value)}/></label><button disabled={busy}>Acceder</button><p>Recuperación exclusivamente desde la consola autorizada.</p></form>:<>
 <button disabled={busy} onClick={()=>void act(async()=>{await api("/logout","POST");setData(null)})}>Cerrar sesión</button>
 <form onSubmit={e=>{e.preventDefault();void act(async()=>{await api("/institution","PUT",data.institution);await load()})}}><h3>Centro educativo</h3>{([["name","Nombre"],["code","Código"],["locality","Localidad"],["province","Provincia"],["contact_email","Correo de contacto"]] as [keyof Institution,string][]).map(([k,l])=><label key={k}>{l}<input required={k==="name"} value={data.institution[k]} onChange={e=>setData({...data,institution:{...data.institution,[k]:e.target.value}})}/></label>)}<button disabled={busy}>Guardar centro</button></form>
 <form onSubmit={e=>{e.preventDefault();void act(async()=>{await api("/institution/years","POST",{start_year:year});await load()})}}><h3>Cursos académicos</h3><label>Año inicial<input type="number" min={2000} max={2200} value={year} onChange={e=>setYear(Number(e.target.value))}/></label><button disabled={busy}>Añadir curso</button>{data.years.map(y=><p key={y.id}>{y.start_year}/{y.start_year+1} {y.active?"· Activo":<button type="button" disabled={busy} onClick={()=>void act(async()=>{await api("/institution/years/"+y.id+"/activate","PUT");await load()})}>Activar</button>}</p>)}</form>
 <form onSubmit={e=>{e.preventDefault();void act(async()=>{await api("/institution/subjects","POST",{...subject,language:subject.language||null});setSubject({code:"",name:"",language:""});await load()})}}><h3>Materias e idiomas</h3>{data.subjects.map(s=><p key={s.id}>{s.code} · {s.name} {s.language&&"("+s.language+")"}</p>)}<label>Código<input required pattern="[A-Z][A-Z0-9_]{1,23}" value={subject.code} onChange={e=>setSubject({...subject,code:e.target.value.toUpperCase()})}/></label><label>Nombre<input required value={subject.name} onChange={e=>setSubject({...subject,name:e.target.value})}/></label><label>Idioma (opcional, p. ej. de)<input value={subject.language} onChange={e=>setSubject({...subject,language:e.target.value})}/></label><button disabled={busy}>Añadir materia o idioma</button></form>
 <form onSubmit={e=>{e.preventDefault();void act(async()=>{await api("/institution/groups","POST",group);setGroup(g=>({...g,name:""}));await load()})}}><h3>Grupos ficticios</h3><label>Curso<select required value={group.year_id} onChange={e=>setGroup({...group,year_id:Number(e.target.value)})}><option value={0} disabled>Seleccione</option>{data.years.map(y=><option key={y.id} value={y.id}>{y.start_year}/{y.start_year+1}</option>)}</select></label><label>Grupo<input required placeholder="2.º ESO A" value={group.name} onChange={e=>setGroup({...group,name:e.target.value})}/></label><label>Capacidad<input type="number" min={1} max={33} value={group.capacity} onChange={e=>setGroup({...group,capacity:Number(e.target.value)})}/></label><button disabled={busy||!group.year_id}>Crear grupo</button>{data.groups.map(g=><p key={g.id}>{g.name} · {g.capacity} plazas ficticias</p>)}</form>
 <AdminTeachers/>
 </>}</div>
}
