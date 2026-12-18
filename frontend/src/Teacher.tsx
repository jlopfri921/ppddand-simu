import {TeachingHelp,Actions,type Direct} from "./TeachingHelp"
const SessionPlan=lazy(()=>import("./SessionPlan"));
import {TaskBar,type Shortcut} from "./TaskBar"
import {Desk,Assemble} from "./Workbench";
const GuidedExam=lazy(()=>import("./GuidedExam"));
import {gradeOptions} from "./educationGrades";
import {lazy,useEffect,useState} from "react";
const Convocations=lazy(()=>import("./Convocations"));
const Rubrics=lazy(()=>import("./Rubrics"));
const OpenModel=lazy(()=>import("./OpenModel"));
const CompositeBuilder=lazy(()=>import("./CompositeBuilder"));
const QuestionBank=lazy(()=>import("./QuestionBank"));
const Stimuli=lazy(()=>import("./Stimuli"));
const Campaigns=lazy(()=>import("./Campaigns"));
const MediaLibrary=lazy(()=>import("./MediaLibrary"));
const ReleasedReview=lazy(()=>import("./ReleasedReview"));
const EvaluationProfiles=lazy(()=>import("./EvaluationProfiles"));
const ContentInventory=lazy(()=>import("./ContentInventory"));
const CorrectionDashboard=lazy(()=>import("./Correction"));
const AnalysisDashboard=lazy(()=>import("./AnalysisDashboard"));
const ReportsDashboard=lazy(()=>import("./ReportsDashboard"));
import {ApplicatorDashboard} from "./Preparation";
import ManagementNav,{Icon,type ManagerPage} from "./ManagementNav"

type User={id:number;idea_id:string;roles:string[]};

const contextKey="simulator.teacher.context";
function readContext(uid:number){try{const p=JSON.parse(sessionStorage.getItem(contextKey)??"null");if(p?.uid===uid)return {year:/^(all|20[0-9]{2}|21[0-9]{2}|2200)$/.test(p.year)?p.year:"all",grade:gradeOptions.some(g=>g.code===p.grade)?p.grade:""}}catch{}return {year:"all",grade:""}}

async function api(path:string,body?:unknown){
 const r=await fetch("/api/teacher/"+path,{method:body===undefined?"GET":"POST",headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 if(!r.ok){const d=await r.json().catch(()=>({}));throw Error(typeof d?.detail==="string"?d.detail:"Operación no disponible");}
 return r.json();
}
export default function Teacher(){
 const [user,setUser]=useState<User|null>(null),[activation,setActivation]=useState(false),[id,setId]=useState(""),[code,setCode]=useState(""),[password,setPassword]=useState(""),[message,setMessage]=useState(""),[busy,setBusy]=useState(false);
 const [academicYear,setAcademicYear]=useState("all"),[grade,setGrade]=useState("");
 const [contextReady,setContextReady]=useState(false),[availableYears,setAvailableYears]=useState<number[]>([]);
 const [selectedDraft,selectDraft]=useState<number>();

 const [advanced,setAdvanced]=useState(false),[activity,setActivity]=useState(false)
 const [shortcut,setShortcut]=useState<Shortcut>()
 const [managerOpen,setManagerOpen]=useState(false);
 const [draftList,showList]=useState(false);
 const [managerPage,setManagerPage]=useState<ManagerPage>("home");
 const [correctorOpen,setCorrectorOpen]=useState(false);
 const [analysisOpen,setAnalysisOpen]=useState(false);
 const [reportsOpen,setReportsOpen]=useState(false);
 const [applicatorOpen,setApplicatorOpen]=useState(false);
 useEffect(()=>{api("me").then(setUser).catch(()=>{})},[]);
 useEffect(()=>{if(!user)return;const p=readContext(user.id);setAcademicYear(p.year);setGrade(p.grade);setContextReady(true);let alive=true;if(user.roles.some(r=>r==="manager"||r==="applicator")){Promise.all([api("convocations"),api("convocations/catalog")]).then(([l,c])=>{if(alive)setAvailableYears(Array.from(new Set<number>([...(l.convocations??[]).map((v:any)=>v.academic_start_year),...(c.groups??[]).map((g:any)=>g.start_year)].filter((y:any)=>Number.isInteger(y)))).sort((a,b)=>b-a))}).catch(()=>{})}return()=>{alive=false}},[user]);
 useEffect(()=>{if(user&&contextReady)try{sessionStorage.setItem(contextKey,JSON.stringify({uid:user.id,year:academicYear,grade}))}catch{}},[user,contextReady,academicYear,grade]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn()}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false);setPassword("");setCode("")}}
 function go(page:ManagerPage,draft?:number){
  setActivity(false);setShortcut(undefined)
  selectDraft(draft)
  showList(page==="builder"&&draft===0)
  setManagerPage(page)
  document.getElementById("staff-work")?.focus({preventScroll:true})
  window.scrollTo(0,0)
 }
 return <div className={user?"admin staff":"admin staff-login"}>
 <p role="status">{message|| (busy?"Procesando solicitud…":"")}</p>
 {user?<><div className="staff-session"><h1 tabIndex={-1}>{managerOpen?"Gestión de pruebas":applicatorOpen?"Aplicación":correctorOpen?"Corrección":analysisOpen?"Análisis":reportsOpen?"Perfil de informes":"Mis perfiles"}</h1><p>Usuario: {user.idea_id}</p><button disabled={busy} onClick={()=>void act(async()=>{await api("logout",{});setUser(null);setAdvanced(false);setActivity(false);setShortcut(undefined);selectDraft(undefined);showList(false);setContextReady(false);setAvailableYears([]);try{sessionStorage.removeItem(contextKey)}catch{}setAcademicYear("all");setGrade("");setManagerOpen(false);setManagerPage("home");setApplicatorOpen(false);setCorrectorOpen(false);setAnalysisOpen(false);setReportsOpen(false)})}>Cerrar sesión</button></div>
 <TeachingHelp compact={managerOpen||applicatorOpen||correctorOpen||analysisOpen||reportsOpen} topic={managerOpen?(managerPage==="home"?"manager":managerPage):applicatorOpen?"applicator":correctorOpen?"corrector":analysisOpen?"analysis":reportsOpen?"results":"home"} advanced={advanced} toggle={()=>setAdvanced(!advanced)}/>
 {managerOpen&&user.roles.includes("manager")?<><div className="staff-tools"><button onClick={()=>setManagerOpen(false)}>Volver al escritorio</button>
 {managerOpen&&user.roles.includes("manager")&&<details className="staff-context"><summary>Curso y nivel · {academicYear==="all"?"Todos los cursos":academicYear+"-"+(Number(academicYear)+1)} · {gradeOptions.find(g=>g.code===grade)?.label??"Todos los niveles"}</summary><fieldset className="admin-filters" aria-label="Contexto de trabajo docente"><legend>Contexto de trabajo</legend><label>Curso académico global<select value={academicYear} onChange={e=>setAcademicYear(e.target.value)}><option value="all">Todos los cursos</option>{Array.from(new Set([...availableYears,...(academicYear!=="all"?[Number(academicYear)]:[])])).sort((a,b)=>b-a).map(y=><option key={y} value={String(y)}>{y}-{y+1}</option>)}</select></label><label>Nivel educativo global<select value={grade} onChange={e=>setGrade(e.target.value)}><option value="">Todos los niveles</option>{gradeOptions.map(g=><option key={g.code} value={g.code}>{g.label}</option>)}</select></label><small>Filtra convocatorias y aplicación; el constructor utiliza el nivel al abrirse. Otros módulos conservan sus propios filtros.</small></fieldset></details>}</div>
 <ManagementNav page={managerPage} go={go}/>
 <div className="work-page" id="staff-work" tabIndex={-1} data-page={managerPage}>
 {managerPage==="home"?<div className="work-home">
  <h2>Preparar una prueba</h2>
  <div className="work-actions">
   <button onClick={()=>go("guide")}><Icon name="guide"/><span>Creación guiada<small>Actividad, rúbrica y examen paso a paso</small></span></button>
   <button onClick={()=>go("assemble")}><Icon name="library"/><span>Generar desde el banco<small>Selecciona preguntas por materia y criterio</small></span></button>
   <button onClick={()=>go("plan")}><Icon name="calendar"/><span>Programar simulacro<small>Jornadas, pruebas sueltas y seguimiento</small></span></button>
  </div>
  <Desk owner={user.id} scope={{academicYear,grade}} open={go} sessions={status=>{go("convocations");setShortcut(status)}}/>
 </div>:managerPage==="full"?<SessionPlan go={go}/>:managerPage==="templates"?<><h2>Modelos de ejemplo</h2><StarterBank navigate={go}/></>



 :managerPage==="assemble"?<Assemble open={()=>go("builder",0)}/>:managerPage==="plan"?<Campaigns advanced={advanced} next={()=>{setAcademicYear("all");setGrade("");setManagerPage("convocations")}}/>:managerPage==="guide"?<GuidedExam full={()=>go("full")} open={()=>go("builder",0)}/>:managerPage==="inventory"?<ContentInventory/>:managerPage==="profiles"?<EvaluationProfiles userId={user.id}/>:managerPage==="released"?<ReleasedReview/>:(managerPage==="builder"||managerPage==="import")?<CompositeBuilder initialId={selectedDraft} initialDrafts={draftList} key={managerPage} initialImport={managerPage==="import"} initialGrade={grade}/>:managerPage==="media"?<MediaLibrary/>:managerPage==="stimuli"?<Stimuli/>:managerPage==="bank"?<QuestionBank initialCreate={activity}/>:managerPage==="rubrics"?<Rubrics/>:managerPage==="model"?<OpenModel/>:<Convocations initialStatus={shortcut} userId={user.id} academicYear={academicYear} setAcademicYear={setAcademicYear} grade={grade} setGrade={setGrade}/>}</div></>:applicatorOpen&&user.roles.includes("applicator")?<><button onClick={()=>setApplicatorOpen(false)}>Volver al escritorio</button><ApplicatorDashboard academicYear={academicYear} setAcademicYear={setAcademicYear} grade={grade} setGrade={setGrade}/></>:correctorOpen&&user.roles.includes("corrector")?<><button onClick={()=>setCorrectorOpen(false)}>Volver al escritorio</button><CorrectionDashboard pendingOnly={shortcut==="pending"}/></>:analysisOpen&&user.roles.some(r=>r==="analysis"||r==="leadership")?<><button onClick={()=>setAnalysisOpen(false)}>Volver al escritorio</button><AnalysisDashboard canWriteReferences={user.roles.includes("leadership")}/></>:reportsOpen&&user.roles.some(r=>r==="results"||r==="leadership")?<><button onClick={()=>setReportsOpen(false)}>Volver al escritorio</button><ReportsDashboard/></>:<ProfileMenu advanced={advanced} owner={user.id} roles={user.roles} busy={busy} open={(r,task)=>void act(async()=>{
   await api("spaces/"+r);
   document.querySelector<HTMLElement>(".staff-session h1")?.focus();
   setShortcut(task==="activity"||task==="guide"||task==="plan"?undefined:task)
   if(task==="active"||task==="draft"||task==="open"){setAcademicYear("all");setGrade("")}
   if(r==="manager"){setActivity(task==="activity");showList(false);selectDraft(undefined);setManagerOpen(true);setManagerPage(task==="activity"?"bank":task==="guide"||task==="plan"||task==="full"?task:task?"convocations":"home")}
   else if(r==="applicator")setApplicatorOpen(true)
   else if(r==="corrector")setCorrectorOpen(true)
   else if(r==="analysis")setAnalysisOpen(true)
   else if(r==="results")setReportsOpen(true)
 })}/> }</>:<><h1>Acceso del profesorado</h1><button onClick={()=>{setActivation(!activation);setPassword("");setCode("")}}>{activation?"Volver a identificación":"Activar cuenta"}</button><form onSubmit={e=>{e.preventDefault();void act(async()=>{if(activation){await api("activate",{code,password});setActivation(false);setMessage("Cuenta activada. Identifíquese.")}else{await api("login",{idea_id:id,password});setUser(await api("me"))}})}}>{activation?<label>Código de activación<input required value={code} onChange={e=>setCode(e.target.value)}/></label>:<label>Identificador IdEA<input required autoComplete="username" value={id} onChange={e=>setId(e.target.value)}/></label>}<label>{activation?"Nueva contraseña propia":"Contraseña del simulador"}<input required type="password" minLength={activation?12:undefined} autoComplete={activation?"new-password":"current-password"} value={password} onChange={e=>setPassword(e.target.value)}/></label><p>No utilice su contraseña real de Séneca.</p><button disabled={busy}>{activation?"Activar":"Acceder"}</button></form></>}</div>
}

const profileGroups = [
 {title:"Profesorado de gestión", items:[
   ["manager","Gestor","Diseñar exámenes y organizar pruebas programadas."],
   ["analysis","Análisis","Interpretar los resultados por competencia."],
   ["results","Informes","Preparar informes para el centro."]
 ]},
 {title:"Profesorado aplicador y corrector",items:[
   ["applicator","Aplicador","Iniciar y supervisar pruebas asignadas."],
   ["corrector","Corrector","Revisar y calificar respuestas."]
 ]}
] as const;

function ProfileMenu({owner,roles,busy,open,advanced}:{advanced:boolean,owner:number,roles:string[],busy:boolean,open:(role:string,task?:Shortcut|Direct)=>void}){
 const allowed = new Set(roles);
 if(allowed.has("leadership")){
   allowed.add("analysis");
   allowed.add("results");
 }
 const groups = profileGroups.map(group=>({
   title:group.title, items:group.items.filter(([id])=>allowed.has(id))
 })).filter(group=>group.items.length);
 return <nav className={"profile-menu"+(advanced?"":" daily-simple")} aria-label="Escritorio docente">
   {!groups.length ? <p>No tienes perfiles habilitados. Consulta con la administración del centro.</p> : <>
     <p>{roles.includes("leadership")?"Dirección · ":""}{advanced?"Elige tu perfil de trabajo.":"¿Qué quieres hacer hoy?"}</p>
     {!advanced&&<Actions allowed={allowed} busy={busy} open={open}/>}
     <TaskBar owner={owner} roles={roles} busy={busy} open={open}/>
     {groups.map(group=><section key={group.title} aria-label={group.title}>
       <h2>{group.title}</h2>
       {group.items.map(([id,title,description])=><article key={id}>
         <Icon name={({manager:"design",analysis:"analysis",results:"library",applicator:"calendar",corrector:"corrector"} as const)[id]}/><h3>{title}</h3>
         <p id={"task-"+id}>{description}</p>
         <button disabled={busy} aria-describedby={"task-"+id} onClick={()=>open(id)}>Abrir {title}<span aria-hidden="true"> →</span></button>
       </article>)}
     </section>)}
     <details><summary>Formación y ayuda</summary>
       <ol><li>Elige tu tarea. Para practicar sin alumnado, usa un ensayo técnico con datos ficticios.</li><li>Abre Ayuda rápida en la pantalla donde tengas dudas. El modo Avanzado reúne la planificación en una sola página.</li><li>Una convocatoria es una prueba programada. Cada plaza corresponde a un puesto numerado y cada parte tiene su propia tarjeta.</li></ol>
       <p>Usa «Volver al escritorio» para cambiar de perfil. Si falta un acceso, solicita la asignación del perfil a la administración del centro.</p>
     </details>
   </>}
 </nav>
}

function StarterBank({navigate}:{navigate:(page:ManagerPage)=>void}){
 const [saving,setSaving]=useState(false);
 const [notice,setNotice]=useState("");
 const [collection,choose]=useState("mat");
 const [installed,setInstalled]=useState(false);
 async function install(){
   if(saving||installed)return;
   setSaving(true);
   setNotice("Guardando la colección…");
   try{
     const data=await api("exam-drafts/starter-mat",{confirmed:true,collection});
     setInstalled(true);
     setNotice("Borrador "+data.id+" creado. Ábrelo en Constructor de exámenes → Mis borradores.");
   }catch(error){
     setNotice(error instanceof Error?error.message:"Comprueba el inventario antes de volver a intentarlo.");
   }finally{setSaving(false)}
 }
 return <article className="starter-bank">
   <div><small>BANCO DE SIMULACROS · 2.º ESO</small>
   <label>Selecciona un modelo<select value={collection} disabled={saving} onChange={e=>{choose(e.target.value);setInstalled(false);setNotice("")}}>
    <option value="mat">Matemáticas · La Campiña en cifras</option>
    <option value="costa">Matemáticas · Un día en la costa</option>
    <option value="len">Lengua · Voces del barrio</option>
    <option value="eng">Inglés · Around town</option>
    <option value="fra">Francés · La vie du quartier</option>
   </select></label>
   <p>60 minutos · 20 preguntas · {["mat","costa"].includes(collection)?"15 automáticas y 5 con rúbrica":"16 automáticas y 4 con rúbrica · Audio sintético"}</p>
   <details><summary>Contenido y criterios</summary><p>Propuesta generada con IA para revisión docente según el anexo II de la Orden andaluza de 30 de mayo de 2023. Sin equivalencia oficial.</p>
   <p>La carga añade los recursos al banco compartido y guarda el examen como borrador privado del gestor. No abre ninguna convocatoria.</p></details>
   <p role="status">{notice}</p></div>
   {installed?<button onClick={()=>navigate("builder")}>Ir al constructor</button>:<button disabled={saving} onClick={()=>void install()}>Crear borrador y cargar banco</button>}
 </article>
}
