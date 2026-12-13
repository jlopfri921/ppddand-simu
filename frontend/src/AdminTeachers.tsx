import {useEffect,useState} from "react";
const presets=[{label:"Gestión de pruebas",roles:["manager"]},{label:"Equipo directivo (gestión, análisis e informes)",roles:["manager","leadership"]},{label:"Profesorado aplicador",roles:["applicator"]},{label:"Aplicador y corrector",roles:["applicator","corrector"]}];
const roles=[["manager","Gestor"],["applicator","Aplicador"],["corrector","Corrector"],["analysis","Analista"],["results","Informes"],["leadership","Dirección"]];
type Teacher={id:number;idea_id:string;email:string;roles:string[];enabled:boolean;activated:boolean};
type Draft={roles:string[];enabled:boolean};
async function api(path:string,method="GET",body?:unknown){
 const r=await fetch("/api/admin/teachers"+path,{method,headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Operación no disponible ("+r.status+")");return d;
}
function Roles({value,onChange,disabled}:{value:string[];onChange:(v:string[])=>void;disabled:boolean}){
 return <fieldset disabled={disabled}><legend>Permisos autorizados</legend><label>Configuración predefinida<select value="" onChange={e=>{const preset=presets[Number(e.target.value)];if(preset&&e.target.value!=="")onChange([...preset.roles])}}><option value="">Seleccionar configuración (opcional)</option>{presets.map((p,i)=><option key={p.label} value={i}>{p.label}</option>)}</select></label><p>La configuración sustituye la selección de permisos actual, sin guardar automáticamente. Revise las casillas antes de confirmar. La administración técnica utiliza una cuenta independiente.</p>{roles.map(([id,label])=><label key={id} className="role-option"><input type="checkbox" checked={value.includes(id)} onChange={e=>onChange(e.target.checked?[...value,id]:value.filter(x=>x!==id))}/>{label}</label>)}</fieldset>
}
function changed(t:Teacher,d?:Draft){return !!d&&(t.enabled!==d.enabled||[...t.roles].sort().join(",")!==[...d.roles].sort().join(","))}
export default function AdminTeachers({onDirtyChange}:{onDirtyChange?:(dirty:boolean)=>void}){
 const [list,setList]=useState<Teacher[]>([]),[drafts,setDrafts]=useState<Record<number,Draft>>({}),[idea,setIdea]=useState(""),[email,setEmail]=useState(""),[selected,setSelected]=useState<string[]>([]),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[code,setCode]=useState<{activation_code:string;expires_at:string}|null>(null);
 const [search,setSearch]=useState(""),[roleFilter,setRoleFilter]=useState("all"),[accountFilter,setAccountFilter]=useState("all");
 const visible=list.filter(t=>(t.idea_id+" "+t.email).toLocaleLowerCase("es").includes(search.trim().toLocaleLowerCase("es"))&&(roleFilter==="all"||t.roles.includes(roleFilter))&&(accountFilter==="all"||(accountFilter==="disabled"?!t.enabled:accountFilter==="pending"?t.enabled&&!t.activated:t.enabled&&t.activated)));
 const dirtyCount=list.filter(t=>changed(t,drafts[t.id])).length;
 const dirty=dirtyCount>0||!!idea.trim()||!!email.trim()||selected.length>0;
 useEffect(()=>{onDirtyChange?.(dirty);return ()=>onDirtyChange?.(false)},[dirty,onDirtyChange]);
 useEffect(()=>{if(!dirty)return;const warn=(e:BeforeUnloadEvent)=>{e.preventDefault();e.returnValue=""};window.addEventListener("beforeunload",warn);return ()=>window.removeEventListener("beforeunload",warn)},[dirty]);
 async function load(savedId?:number,discard=false){const d=await api("");const teachers:Teacher[]=d.teachers;setList(teachers);setDrafts(old=>Object.fromEntries(teachers.map(t=>{const previous=list.find(x=>x.id===t.id);return [t.id,!discard&&t.id!==savedId&&previous&&changed(previous,old[t.id])?old[t.id]:{roles:t.roles,enabled:t.enabled}]})));}
 useEffect(()=>{load().catch(e=>setMessage(e.message))},[]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");setCode(null);try{await fn();setMessage("Operación completada")}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false)}}
 function patch(id:number,d:Draft){setDrafts(old=>({...old,[id]:d}))}
 return <div><h3>Gestión del profesorado</h3><p role="status">{message}</p><p>Utilice el identificador IdEA únicamente como identificador. No solicite contraseñas de Séneca.</p>
 <form onSubmit={e=>{e.preventDefault();void act(async()=>{const result=await api("","POST",{idea_id:idea,email,roles:selected});setCode(result);setIdea("");setEmail("");setSelected([]);setSearch("");setRoleFilter("all");setAccountFilter("all");await load()})}}>
 <h4>Alta docente</h4><label>Identificador IdEA<input required maxLength={100} pattern="[a-zA-Z0-9._-]{1,100}" value={idea} onChange={e=>setIdea(e.target.value)}/></label>
 <label>Correo corporativo<input required type="email" maxLength={254} value={email} onChange={e=>setEmail(e.target.value)}/></label><Roles value={selected} onChange={setSelected} disabled={busy}/><button disabled={busy||!selected.length}>Crear cuenta y código</button></form>
 {code&&<article><h4>Código de activación privado</h4><p>Entregar exclusivamente al docente autorizado. No se volverá a mostrar.</p><code style={{overflowWrap:"anywhere"}}>{code.activation_code}</code><p>Caduca: {new Date(code.expires_at).toLocaleString("es-ES")}</p><button onClick={()=>navigator.clipboard.writeText(code.activation_code).then(()=>setMessage("Código copiado")).catch(()=>setMessage("No se pudo copiar; seleccione el código manualmente"))}>Copiar código</button> <button onClick={()=>setCode(null)}>Ocultar código</button></article>}
 <BulkTeachers visible={visible} blocked={dirty||busy} refresh={()=>load()}/><h4>Docentes registrados ({list.length})</h4><p>{list.filter(t=>t.enabled&&t.activated).length} activados y habilitados · {list.filter(t=>t.enabled&&!t.activated).length} pendientes · {list.filter(t=>!t.enabled).length} deshabilitados · {dirtyCount} permisos sin guardar</p><div className="admin-filters"><label>Buscar docente<input type="search" value={search} onChange={e=>setSearch(e.target.value)} placeholder="Identificador o correo"/></label><label>Filtrar por perfil<select value={roleFilter} onChange={e=>setRoleFilter(e.target.value)}><option value="all">Todos los perfiles</option>{roles.map(([id,label])=><option key={id} value={id}>{label}</option>)}</select></label><label>Estado de cuenta<select value={accountFilter} onChange={e=>setAccountFilter(e.target.value)}><option value="all">Todos los estados</option><option value="active">Activada y habilitada</option><option value="pending">Pendiente de activación</option><option value="disabled">Deshabilitada</option></select></label></div><p>{visible.length} docentes encontrados</p><button disabled={busy} onClick={()=>{if(!dirtyCount||window.confirm("¿Actualizar el listado y descartar los cambios de permisos sin guardar?"))void act(()=>load(undefined,true))}}>Actualizar listado</button>
 {visible.map(t=>{const d=drafts[t.id];if(!d)return null;return <form key={t.id} onSubmit={e=>{e.preventDefault();if(!changed(t,d)||!window.confirm("¿Guardar estos permisos? Se revocarán las sesiones existentes del docente."))return;void act(async()=>{await api("/"+t.id+"/permissions","PUT",d);await load(t.id)})}}><h4>{t.idea_id}</h4><p>{t.email} · {t.activated?"Cuenta activada":"Pendiente de activación"} · {t.enabled?"Habilitada":"Deshabilitada"}</p><Roles value={d.roles} onChange={v=>patch(t.id,{...d,roles:v})} disabled={busy}/><label className="role-option"><input type="checkbox" checked={d.enabled} onChange={e=>patch(t.id,{...d,enabled:e.target.checked})}/>Cuenta habilitada</label><p>Guardar permisos revoca las sesiones existentes.</p><p>{changed(t,d)?"Cambios de permisos sin guardar":"Permisos guardados"}</p><button disabled={busy||!d.roles.length||!changed(t,d)}>Guardar permisos</button> <button type="button" disabled={busy||!changed(t,d)} onClick={()=>patch(t.id,{roles:t.roles,enabled:t.enabled})}>Restablecer permisos</button> {!t.activated&&t.enabled&&<button type="button" disabled={busy} onClick={()=>{if(window.confirm("¿Regenerar el código privado de activación? Entregue únicamente el nuevo código al docente autorizado."))void act(async()=>{setCode(await api("/"+t.id+"/activation","POST"))})}}>Regenerar código</button>}</form>})}</div>
}

function BulkTeachers({visible,refresh,blocked}:{visible:Teacher[];refresh:()=>Promise<void>;blocked:boolean}){
 const [raw,edit]=useState(""),[preview,setPreview]=useState<{idea_id:string;email:string;roles:string[]}[]>([])
 const [action,choose]=useState("add"),[extra,setRoles]=useState<string[]>([]),[busy,lock]=useState(false),[message,notify]=useState("")
 const [ids,pick]=useState<number[]>([])
 const selected=visible.filter(x=>ids.includes(x.id))
 async function run(mode:"check"|"create"|"change"){
  lock(true);notify("")
  try{
   if(mode==="change"){
    if(!window.confirm("Se modificarán "+selected.length+" cuentas y se cerrarán sus sesiones. ¿Continuar?"))return
    await api("/batch-permissions","PUT",{teacher_ids:selected.map(t=>t.id),operation:action,roles:extra})
    pick([]);setRoles([]);notify("Cuentas actualizadas.")
   }else{
    const rows=raw.trim().split(/\r?\n/).filter(Boolean).map((line,i)=>{
     const [idea_id,email,profile,...other]=line.split(/[;\t,]/).map(s=>s.trim())
     const keys=profile?.split("|").map(s=>roles.find(([k,n])=>[k,n.toLowerCase()].includes(s.trim().toLowerCase()))?.[0]??"")??[]
     if(!idea_id||!email||!keys.length||keys.includes("")||other.length)throw Error("Revisa la fila "+(i+1))
     return {idea_id,email,roles:keys}
    })
    if(rows.length<1||rows.length>100)throw Error("Introduce de 1 a 100 filas.")
    const result=await api("/batch","POST",{teachers:rows,apply:mode==="create"})
    if(mode==="check"){setPreview(rows);notify(result.count+" filas válidas. Comprueba los perfiles antes de crear.");return}
    setPreview([]);edit("");notify(result.count+" cuentas creadas. Genera el código privado de cada cuenta cuando vayas a entregarlo.")
   }
   await refresh()
  }catch(e){notify((e as Error).message)}finally{lock(false)}
 }
 return <details><summary>Importación y cambios colectivos</summary>
 {blocked&&<p>Guarda o descarta los cambios individuales antes de continuar.</p>}
 <fieldset disabled={busy||blocked} className="flow-panel"><legend>Alta por lotes</legend>
 <p>Pega tres columnas de Excel o carga un CSV sin encabezados. Usa IdEA, correo y perfiles separados por |. Máximo 100 cuentas nuevas.</p>
 <small>Ejemplo · docente01;docente01@example.org;Aplicador|Corrector</small>
 <label>Archivo CSV<input type="file" accept=".csv,.tsv" onChange={async e=>{const f=e.target.files?.[0];setPreview([]);edit("");if(!f)return;if(f.size>100000){notify("El archivo excede 100 kB.");return}edit(await f.text())}}/></label>
 <label>Filas de alta<textarea value={raw} onChange={e=>{edit(e.target.value);setPreview([])}}/></label>
 <button disabled={!raw.trim()} onClick={()=>void run("check")}>Validar lote</button>
 {preview.length>0&&<><ul>{preview.map(r=><li key={r.idea_id}>{r.idea_id} · {r.email} · {r.roles.join(", ")}</li>)}</ul><button onClick={()=>void run("create")}>Confirmar altas</button></>}
 </fieldset>
 <p role="status">{message}</p>
 <fieldset disabled={busy||blocked} className="flow-panel"><legend>Cuentas del listado filtrado</legend>
 <button onClick={()=>pick(visible.map(t=>t.id))}>Seleccionar visibles</button>{" "}<button onClick={()=>pick([])}>Limpiar selección</button>
 <div className="guide-grid">{visible.map(t=><label key={t.id}><input type="checkbox" checked={ids.includes(t.id)} onChange={e=>pick(e.target.checked?[...ids,t.id]:ids.filter(x=>x!==t.id))}/>{t.idea_id}</label>)}</div>
 <label>Operación<select value={action} onChange={e=>choose(e.target.value)}><option value="add">Añadir permisos sin retirar los actuales</option><option value="enable">Habilitar cuentas</option><option value="disable">Deshabilitar y anular códigos de activación</option></select></label>
 {action==="add"&&roles.map(([id,n])=><label key={id}><input type="checkbox" checked={extra.includes(id)} onChange={e=>setRoles(e.target.checked?[...extra,id]:extra.filter(x=>x!==id))}/>{n}</label>)}
 <button disabled={!selected.length||selected.length>100||action==="add"&&!extra.length} onClick={()=>void run("change")}>Aplicar a {selected.length} cuentas</button>
 </fieldset></details>
}
