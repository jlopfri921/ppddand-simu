import {StarterLanguages} from "./LanguageGrid"
import {useEffect,useState} from "react"
import {request} from "./Workbench"
import type {ManagerPage} from "./ManagementNav"

const names={LEN:"Lengua castellana",MAT:"Matemáticas",ENG:"Inglés",FRA:"Francés"}
type Subject=keyof typeof names
type Source={id:number;revision:number;subject:Subject;title:string}
type Part={title:string;subject:Subject;units:string[];audio:boolean;rubrics:number;pending:number;mapped:number;criteria:string[];competencies:string[];id?:number;existing?:boolean}
export default function SessionPlan({go}:{go:(page:ManagerPage,draft?:number)=>void}){
 const [sources,setSources]=useState<Source[]>([])
 const [scope,setScope]=useState<Subject|"all">("all")
 const [language,setLanguage]=useState<"ENG"|"FRA"|"both">("ENG")
 const [selection,choose]=useState<Partial<Record<Subject,number>>>({})
 const [visual,design]=useState("modern")
 const [parts,list]=useState<Part[]>([])
 const [message,notify]=useState(""),[busy,lock]=useState(true)
 const [saved,finish]=useState(false)
 const subjects:Subject[]=scope!=="all"?[scope]:language==="both"?["LEN","MAT","ENG","FRA"]:["LEN","MAT",language]
 const options=(s:Subject)=>sources.filter(x=>x.subject===s)
 const selected=subjects.map(s=>options(s).find(x=>x.id===selection[s])??options(s)[0])
 function reset(){list([]);finish(false);notify("")}
 async function load(){
  reset();lock(true)
  try{setSources((await request("session-plans/sources")).sources)}
  catch(e){setSources([]);notify((e as Error).message)}
  finally{lock(false)}
 }
 useEffect(()=>{void load()},[])
 async function run(create:boolean){
  if(busy||selected.some(x=>!x))return
  lock(true);notify("")
  try{
   const body={visual,sources:selected.map(({id,revision})=>({id,revision}))}
   const data=await request("session-plans/"+(create?"create":"preview"),body)
   list(data.parts);finish(create)
  }catch(e){notify((e as Error).message)}
  finally{lock(false)}
 }
 const count=parts.filter(p=>!p.existing).length
 return <div className="session-plan">
  <h2>Simulacro completo · 2.º ESO</h2>
  <p>Prepara dos partes por materia con los modelos de tus borradores. Se conservan los originales y sus recursos.</p>
  <fieldset disabled={busy} onChange={reset}><legend>1 · Elige el contenido</legend>
   <div className="guide-grid">
    <label>Alcance<select value={scope} onChange={e=>setScope(e.target.value as typeof scope)}>
     <option value="all">Completo · 6 × 30 min por alumno</option>
     {(Object.keys(names) as Subject[]).map(k=><option key={k} value={k}>{names[k]} · 2 × 30 min</option>)}
    </select></label>
    {scope==="all"&&<label>Idioma<select value={language} onChange={e=>setLanguage(e.target.value as typeof language)}><option value="ENG">Inglés</option><option value="FRA">Francés</option><option value="both">Inglés y Francés a la vez</option></select></label>}
    <label>Diseño del alumnado<select value={visual} onChange={e=>design(e.target.value)}><option value="modern">Moderno</option><option value="classic">Clásico · tipo Junta</option></select></label>
   </div>
   <div className="guide-grid">{subjects.map((s,i)=><label key={s}>{names[s]}
    <select value={selected[i]?.id??0} disabled={!options(s).length} onChange={e=>choose({...selection,[s]:Number(e.target.value)})}>
     {!options(s).length&&<option value={0}>Sin modelo disponible</option>}
     {options(s).map(x=><option key={x.id} value={x.id}>{x.title}</option>)}
    </select></label>)}</div>
   {selected.some(x=>!x)&&!busy?<p>Faltan modelos en tus borradores. <button onClick={()=>go("templates")}>Ver modelos de ejemplo</button></p>:
    <button className="primary-plan" onClick={()=>void run(false)}>Revisar {subjects.length*2} partes</button>}
   <button onClick={()=>void load()}>Actualizar modelos</button>
  </fieldset>
  {subjects.length===4&&<><p>Ocho modelos para el centro. Cada alumno realiza seis partes de 30 minutos, dos de ellas en su idioma. Guarda el reparto para recuperarlo al programar la serie.</p><StarterLanguages/></>}
  <p role="status">{busy?"Comprobando modelos…":message}</p>
  {!!parts.length&&<>
   <h3>2 · {parts.length} partes de 30 minutos · {parts.length*10} preguntas</h3>
   <p>La correspondencia curricular es orientativa. Los datos describen el reparto original. Si una parte ya existe, se conserva con tus cambios.</p>
   <div className="session-parts">{parts.map((p,i)=><article key={i}>
    <small>{names[p.subject]} · {i%2+1}/2 {p.audio&&" · Audio colectivo"}</small>
    <h4>{p.title}</h4>
    <p>{p.units.join(" · ")}</p>
    <p>{p.rubrics} con rúbrica · {p.mapped}/10 con criterio y competencia · {p.pending} sin validar</p>
    <details><summary>Referencias curriculares</summary>
     <p>Competencias específicas · {p.competencies.join(", ")||"Por asignar"}</p>
     <p>Criterios · {p.criteria.join(", ")||"Por asignar"}</p>
    </details>
    {p.id&&<button disabled={busy} onClick={()=>go("builder",p.id)}>{p.existing?"Abrir borrador existente":"Editar borrador"}</button>}
   </article>)}</div>
   {!saved&&count>0?<button className="primary-plan" disabled={busy} onClick={()=>void run(true)}>Crear {count} borradores pendientes</button>:<>
    <p role="status">Las partes están en Mis borradores. Revisa las actividades, valida el material y publica cada modelo antes de programar la serie.</p>
    <button onClick={()=>go("builder",0)}>Ver mis borradores</button>
    <button onClick={()=>go("campaign")}>Campañas de centro</button>
   </>}
   <p>Las adaptaciones de tiempo se asignan por plaza y parte al preparar cada convocatoria. Esta operación no abre sesiones ni genera tarjetas.</p>
  </>}
 </div>
}
