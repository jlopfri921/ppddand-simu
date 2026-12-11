import {useEffect,useState} from "react";
const roles=[["manager","Gestor"],["applicator","Aplicador"],["corrector","Corrector"],["analysis","Analista"],["results","ETCP y mejora"],["leadership","Dirección"]];
type Teacher={id:number;idea_id:string;email:string;roles:string[];enabled:boolean;activated:boolean};
type Draft={roles:string[];enabled:boolean};
async function api(path:string,method="GET",body?:unknown){
 const r=await fetch("/api/admin/teachers"+path,{method,headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Operación no disponible ("+r.status+")");return d;
}
function Roles({value,onChange,disabled}:{value:string[];onChange:(v:string[])=>void;disabled:boolean}){
 return <fieldset disabled={disabled}><legend>Perfiles autorizados</legend>{roles.map(([id,label])=><label key={id} className="role-option"><input type="checkbox" checked={value.includes(id)} onChange={e=>onChange(e.target.checked?[...value,id]:value.filter(x=>x!==id))}/>{label}</label>)}</fieldset>
}
export default function AdminTeachers(){
 const [list,setList]=useState<Teacher[]>([]),[drafts,setDrafts]=useState<Record<number,Draft>>({}),[idea,setIdea]=useState(""),[email,setEmail]=useState(""),[selected,setSelected]=useState<string[]>([]),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[code,setCode]=useState<{activation_code:string;expires_at:string}|null>(null);
 async function load(){const d=await api("");const teachers:Teacher[]=d.teachers;setList(teachers);setDrafts(Object.fromEntries(teachers.map(t=>[t.id,{roles:t.roles,enabled:t.enabled}])));}
 useEffect(()=>{load().catch(e=>setMessage(e.message))},[]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");setCode(null);try{await fn();setMessage("Operación completada")}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false)}}
 function patch(id:number,d:Draft){setDrafts(old=>({...old,[id]:d}))}
 return <div><h3>Gestión del profesorado</h3><p role="status">{message}</p><p>Utilice el identificador IdEA únicamente como identificador. No solicite contraseñas de Séneca.</p>
 <form onSubmit={e=>{e.preventDefault();void act(async()=>{const result=await api("","POST",{idea_id:idea,email,roles:selected});setCode(result);setIdea("");setEmail("");setSelected([]);await load()})}}>
 <h4>Alta docente</h4><label>Identificador IdEA<input required maxLength={100} pattern="[a-zA-Z0-9._-]{1,100}" value={idea} onChange={e=>setIdea(e.target.value)}/></label>
 <label>Correo corporativo<input required type="email" maxLength={254} value={email} onChange={e=>setEmail(e.target.value)}/></label><Roles value={selected} onChange={setSelected} disabled={busy}/><button disabled={busy||!selected.length}>Crear cuenta y código</button></form>
 {code&&<article><h4>Código de activación privado</h4><p>Entregar exclusivamente al docente autorizado. No se volverá a mostrar.</p><code style={{overflowWrap:"anywhere"}}>{code.activation_code}</code><p>Caduca: {new Date(code.expires_at).toLocaleString("es-ES")}</p><button onClick={()=>navigator.clipboard.writeText(code.activation_code).then(()=>setMessage("Código copiado")).catch(()=>setMessage("No se pudo copiar; seleccione el código manualmente"))}>Copiar código</button> <button onClick={()=>setCode(null)}>Ocultar código</button></article>}
 <h4>Docentes registrados ({list.length})</h4><button disabled={busy} onClick={()=>void act(load)}>Actualizar listado</button>
 {list.map(t=>{const d=drafts[t.id];if(!d)return null;return <form key={t.id} onSubmit={e=>{e.preventDefault();void act(async()=>{await api("/"+t.id+"/permissions","PUT",d);await load()})}}><h4>{t.idea_id}</h4><p>{t.email} · {t.activated?"Cuenta activada":"Pendiente de activación"} · {t.enabled?"Habilitada":"Deshabilitada"}</p><Roles value={d.roles} onChange={v=>patch(t.id,{...d,roles:v})} disabled={busy}/><label className="role-option"><input type="checkbox" checked={d.enabled} onChange={e=>patch(t.id,{...d,enabled:e.target.checked})}/>Cuenta habilitada</label><p>Guardar permisos revoca las sesiones existentes.</p><button disabled={busy||!d.roles.length}>Guardar permisos</button> {!t.activated&&t.enabled&&<button type="button" disabled={busy} onClick={()=>void act(async()=>{setCode(await api("/"+t.id+"/activation","POST"))})}>Regenerar código</button>}</form>})}</div>
}
