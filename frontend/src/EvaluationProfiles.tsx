import {useEffect,useState} from "react";
type Profile={schema_version:1;key:string;title:string;reference_kind:"historical_reference"|"synthetic_training";academic_year:string|null;references:string[];presentation:{template:"classic"|"modern";layout:"columns"|"stacked";density:"comfortable"|"compact";palette:"neutral"|"blue"|"high_contrast";show_timer:boolean;show_progress:boolean};structure:{modes:("faithful"|"training")[];durations:number[];default_duration:number;listening_modes:("collective"|"individual")[];warning_minutes:number[]}};
type Version={version_id:number;revision:number;content:Profile;status:string};
type Entry=Version&{id:number;owner_id:number;key:string};
type ProfileEvent={id:number;status:string;actor_id:number;note:string;created_at:string};
function VersionActions({version,owner,userId,busy,onChange,onError}:{version:Version;owner:number;userId:number;busy:boolean;onChange:()=>Promise<void>;onError:(message:string)=>void}){
 const [note,setNote]=useState(""),[events,setEvents]=useState<ProfileEvent[]|null>(null),[pending,setPending]=useState(false);
 const own=owner===userId;
 const actions:{status:string;label:string}[]=version.status==="draft"&&own?[{status:"in_review",label:"Enviar a revisión"},{status:"archived",label:"Archivar"}]:version.status==="in_review"&&!own?[{status:"approved",label:"Aprobar"},{status:"draft",label:"Devolver a borrador"}]:version.status==="approved"&&own?[{status:"archived",label:"Archivar"}]:[];
 async function run(status:string){
  setPending(true);try{await api("/versions/"+version.version_id+"/status",{expected_status:version.status,status,note:note.trim()});setNote("");setEvents(null);await onChange()}catch(e){onError(e instanceof Error?e.message:"Error")}finally{setPending(false)}
 }
 async function viewEvents(){setPending(true);try{setEvents((await api("/versions/"+version.version_id+"/events")).events)}catch(e){onError(e instanceof Error?e.message:"Error")}finally{setPending(false)}}
 return <div><button type="button" disabled={busy||pending} onClick={()=>void viewEvents()}>Historial de decisiones</button>{actions.length>0&&<fieldset disabled={busy||pending}><legend>Decisión sobre revisión {version.revision}</legend><label>Justificación<textarea maxLength={2000} value={note} onChange={e=>setNote(e.target.value)}/></label>{actions.map(action=><button type="button" key={action.status} disabled={!note.trim()} onClick={()=>void run(action.status)}>{action.label}</button>)}</fieldset>}{events&&<ol>{events.map(event=><li key={event.id}>{event.status} · Gestor {event.actor_id} · <time dateTime={event.created_at}>{new Date(event.created_at).toLocaleString("es-ES")}</time> · {event.note}</li>)}</ol>}</div>
}

const initial=():Profile=>({schema_version:1,key:"",title:"",reference_kind:"synthetic_training",academic_year:null,references:[],presentation:{template:"modern",layout:"columns",density:"comfortable",palette:"neutral",show_timer:true,show_progress:true},structure:{modes:["training"],durations:[30,45],default_duration:30,listening_modes:["individual"],warning_minutes:[10,5,1]}});
async function api(path="",body?:unknown){
 const r=await fetch("/api/teacher/profile-management"+path,{method:body===undefined?"GET":"POST",headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Configuración no válida ("+r.status+")");return d;
}
function exportProfile(version:Version){
 const blob=new Blob([JSON.stringify(version.content,null,2)+"\n"],{type:"application/json"});
 const url=URL.createObjectURL(blob);
 const link=document.createElement("a");link.href=url;link.download="perfil-"+version.content.key+"-r"+version.revision+".json";
 document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function numbers(value:string){if(!value.trim())return [];return value.split(",").map(x=>{if(!/^\d+$/.test(x.trim()))throw Error("Introduzca números enteros separados por comas");return Number(x.trim())})}
export default function EvaluationProfiles({userId}:{userId:number}){
 const [entries,setEntries]=useState<Entry[]>([]),[editing,setEditing]=useState<Entry|null>(null),[draft,setDraft]=useState<Profile>(initial),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[history,setHistory]=useState<{id:number;versions:Version[]}|null>(null);
 const [durations,setDurations]=useState("30,45"),[warnings,setWarnings]=useState("10,5,1"),[refs,setRefs]=useState("");
 async function load(){const d=await api();setEntries(d.profiles)}
 useEffect(()=>{load().catch(e=>setMessage(e.message))},[]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn()}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false)}}
 function fill(p:Profile,entry:Entry|null){setEditing(entry);setDraft(structuredClone(p));setDurations(p.structure.durations.join(","));setWarnings(p.structure.warning_minutes.join(","));setRefs(p.references.join("\n"))}
 function reset(){fill(initial(),null)}
 async function importProfile(file:File){
  if(file.size>65536)throw Error("El archivo supera 64 KiB");
  const raw:unknown=JSON.parse(await file.text());
  if(!raw||typeof raw!=="object"||Array.isArray(raw))throw Error("Se requiere un objeto JSON de perfil");
  if(!window.confirm("Importar como nuevo perfil en borrador, sin conservar aprobaciones externas. ¿Continuar?"))return;
  await api("",raw);
  reset();setHistory(null);await load();setMessage("Perfil importado como borrador");
 }
 function patchStructure(p:Partial<Profile["structure"]>){setDraft(d=>({...d,structure:{...d.structure,...p}}))}
 function patchPresentation(p:Partial<Profile["presentation"]>){setDraft(d=>({...d,presentation:{...d.presentation,...p}}))}
 async function save(){
  const profile={...draft,references:refs.split("\n").map(v=>v.trim()).filter(Boolean),structure:{...draft.structure,durations:numbers(durations),warning_minutes:numbers(warnings)}};
  await api(editing?"/"+editing.id+"/versions":"",editing?{expected_revision:editing.revision,profile}:profile);
  reset();setHistory(null);await load();setMessage("Revisión guardada como borrador");
 }
 return <div><h2>Perfiles de evaluación</h2><p>Configuraciones declarativas versionadas. Todavía no se activan en el constructor. La plantilla efectiva se elige por convocatoria.</p><p role="status">{message}</p>
 <form onSubmit={e=>{e.preventDefault();void act(save)}}><h3>{editing?"Nueva revisión de "+editing.key:"Nuevo perfil"}</h3>
 <fieldset disabled={busy}><legend>Identificación y procedencia</legend>
 <label>Identificador<input required disabled={!!editing} pattern="[a-z0-9][a-z0-9-]{2,63}" maxLength={64} value={draft.key} onChange={e=>setDraft({...draft,key:e.target.value})}/></label>
 <label>Título<input required maxLength={160} value={draft.title} onChange={e=>setDraft({...draft,title:e.target.value})}/></label>
 <label>Procedencia<select value={draft.reference_kind} onChange={e=>{const kind=e.target.value as Profile["reference_kind"];setDraft(d=>({...d,reference_kind:kind,structure:{...d.structure,modes:kind==="synthetic_training"?["training"]:d.structure.modes}}))}}><option value="synthetic_training">Entrenamiento sintético</option><option value="historical_reference">Referencia histórica documentada (no certificada)</option></select></label>
 <label>Curso académico<input placeholder="2025/2026" value={draft.academic_year??""} onChange={e=>setDraft({...draft,academic_year:e.target.value||null})}/></label>
 <label>Referencias (una por línea)<textarea value={refs} onChange={e=>setRefs(e.target.value)}/></label></fieldset>
 <fieldset disabled={busy}><legend>Estructura</legend>
 <label>Modalidades<select value={draft.structure.modes.join(",")} onChange={e=>patchStructure({modes:e.target.value.split(",") as Profile["structure"]["modes"]})}><option value="training">Entrenamiento</option>{draft.reference_kind==="historical_reference"&&<><option value="faithful">Fiel</option><option value="faithful,training">Fiel y entrenamiento</option><option value="training,faithful">Entrenamiento y fiel</option></>}</select></label>
 <label>Duraciones permitidas (minutos, separadas por comas)<input required value={durations} onChange={e=>setDurations(e.target.value)}/></label>
 <label>Duración predeterminada<input required type="number" min={5} max={240} value={draft.structure.default_duration} onChange={e=>patchStructure({default_duration:Number(e.target.value)})}/></label>
 <label>Avisos (minutos, separados por comas)<input value={warnings} onChange={e=>setWarnings(e.target.value)}/></label>
 <label>Escucha<select value={draft.structure.listening_modes.join(",")} onChange={e=>patchStructure({listening_modes:e.target.value.split(",") as Profile["structure"]["listening_modes"]})}><option value="collective">Colectiva</option><option value="individual">Individual</option><option value="collective,individual">Ambas</option><option value="individual,collective">Ambas (individual primero)</option></select></label></fieldset>
 <fieldset disabled={busy}><legend>Presentación propuesta (no sustituye la plantilla de convocatoria)</legend>
 <label>Plantilla de referencia<select value={draft.presentation.template} onChange={e=>patchPresentation({template:e.target.value as Profile["presentation"]["template"]})}><option value="classic">Clásica</option><option value="modern">Moderna</option></select></label>
 <label>Distribución<select value={draft.presentation.layout} onChange={e=>patchPresentation({layout:e.target.value as Profile["presentation"]["layout"]})}><option value="columns">Columnas</option><option value="stacked">Vertical</option></select></label>
 <label>Densidad<select value={draft.presentation.density} onChange={e=>patchPresentation({density:e.target.value as Profile["presentation"]["density"]})}><option value="comfortable">Cómoda</option><option value="compact">Compacta</option></select></label>
 <label>Paleta<select value={draft.presentation.palette} onChange={e=>patchPresentation({palette:e.target.value as Profile["presentation"]["palette"]})}><option value="neutral">Neutra</option><option value="blue">Azul</option><option value="high_contrast">Alto contraste</option></select></label>
 <label><input type="checkbox" checked={draft.presentation.show_timer} onChange={e=>patchPresentation({show_timer:e.target.checked})}/> Mostrar temporizador</label>
 <label><input type="checkbox" checked={draft.presentation.show_progress} onChange={e=>patchPresentation({show_progress:e.target.checked})}/> Mostrar progreso</label></fieldset>
 <button disabled={busy}>Guardar revisión en borrador</button> <button type="button" disabled={busy} onClick={reset}>Nuevo formulario</button></form>
 <h3>Intercambio de perfiles</h3><p>El JSON contiene únicamente la configuración declarativa, sin usuarios, decisiones ni credenciales. La importación crea un borrador local; si el identificador existe, debe modificarse en el archivo antes de importarlo.</p><label>Importar perfil JSON<input type="file" accept=".json,application/json" disabled={busy} onChange={e=>{const file=e.target.files?.[0];e.target.value="";if(file)void act(()=>importProfile(file))}}/></label><h3>Biblioteca de perfiles ({entries.length})</h3><button disabled={busy} onClick={()=>void act(load)}>Actualizar perfiles</button>
 {entries.map(entry=><article key={entry.id}><h4>{entry.content.title}</h4><p>{entry.key} · Revisión {entry.revision} · {entry.status}</p><p>{entry.content.structure.durations.join(" / ")} minutos · {entry.content.reference_kind==="synthetic_training"?"Entrenamiento sintético":"Referencia histórica"}</p>{entry.owner_id===userId&&<button disabled={busy} onClick={()=>fill(entry.content,entry)}>Crear nueva revisión</button>} <button disabled={busy} onClick={()=>void act(async()=>setHistory({id:entry.id,versions:(await api("/"+entry.id+"/versions")).versions}))}>Consultar revisiones</button> <button disabled={busy} onClick={()=>exportProfile(entry)}>Exportar JSON</button>
 <VersionActions key={entry.version_id+":"+entry.status} version={entry} owner={entry.owner_id} userId={userId} busy={busy} onError={setMessage} onChange={async()=>{await load();if(history?.id===entry.id)setHistory({id:entry.id,versions:(await api("/"+entry.id+"/versions")).versions});setMessage("Estado actualizado")}}/>
 {history?.id===entry.id&&<ol>{history.versions.map(v=><li key={v.version_id}>Revisión {v.revision} · {v.status} · {v.content.title} <button disabled={busy} onClick={()=>exportProfile(v)}>Exportar revisión JSON</button>{entry.owner_id===userId&&<button disabled={busy} onClick={()=>fill(v.content,entry)}>Recuperar como nueva revisión</button>}{v.version_id!==entry.version_id&&<VersionActions key={v.version_id+":"+v.status} version={v} owner={entry.owner_id} userId={userId} busy={busy} onError={setMessage} onChange={async()=>{await load();setHistory({id:entry.id,versions:(await api("/"+entry.id+"/versions")).versions});setMessage("Estado actualizado")}}/>}</li>)}</ol>}</article>)}</div>
}
