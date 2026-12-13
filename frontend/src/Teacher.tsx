import {Desk,Assemble,Plan} from "./Workbench";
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
const managerModules=[["assemble","Generar desde el banco","Crear modelos sin IA","▦","Diseño de pruebas"],["plan","Programar simulacro","Organizar grupos y personal","◷","Aplicación"],["guide","Creación guiada","Actividad, rúbrica y examen","＋","Diseño de pruebas"],["home","Inicio","Accesos rápidos y orientación","▦","Inicio"],["builder","Constructor de exámenes","Diseñar pruebas completas por unidades y materias","▤","Diseño de pruebas"],["import","Importar prueba completa","Cargar un archivo JSON o ZIP preparado externamente","⇧","Diseño de pruebas"],["model","Crear actividad escrita","Preparar una actividad de respuesta abierta","✎","Diseño de pruebas"],["bank","Banco de preguntas","Crear, revisar e importar preguntas","▦","Bibliotecas"],["rubrics","Biblioteca de rúbricas","Criterios y niveles de corrección","✓","Bibliotecas"],["stimuli","Biblioteca de estímulos","Textos y situaciones de aprendizaje","▧","Bibliotecas"],["media","Biblioteca multimedia","Imágenes y audios","▣","Bibliotecas"],["released","Recursos liberados","Revisar recursos disponibles localmente","◇","Bibliotecas"],["inventory","Inventario de contenidos","Consultar cobertura y procedencia","≡","Bibliotecas"],["profiles","Perfiles de evaluación","Configurar la estructura de las pruebas","⚙","Configuración pedagógica"],["convocations","Convocatorias","Programar y preparar sesiones","▥","Aplicación"],["campaign","Campañas de centro","Organizar convocatorias relacionadas","▦","Aplicación"]] as const;
type ManagerPage=typeof managerModules[number][0];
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
 const [compact,setCompact]=useState(false);
 const [menuOpen,setMenuOpen]=useState(false);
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
 return <div className={user?"admin staff":"admin staff-login"}>
 <p role="status">{message|| (busy?"Procesando solicitud…":"")}</p>
 {user?<><div className="staff-session"><h1 tabIndex={-1}>{managerOpen?"Gestión de pruebas":applicatorOpen?"Aplicación":correctorOpen?"Corrección":analysisOpen?"Análisis":reportsOpen?"Perfil de informes":"Mis perfiles"}</h1><p>Usuario: {user.idea_id}</p><button disabled={busy} onClick={()=>void act(async()=>{await api("logout",{});setUser(null);setContextReady(false);setAvailableYears([]);try{sessionStorage.removeItem(contextKey)}catch{}setAcademicYear("all");setGrade("");setManagerOpen(false);setManagerPage("home");setApplicatorOpen(false);setCorrectorOpen(false);setAnalysisOpen(false);setReportsOpen(false)})}>Cerrar sesión</button></div>{managerOpen&&user.roles.includes("manager")?<><div className="staff-tools"><button onClick={()=>setManagerOpen(false)}>Volver al escritorio</button><button type="button" className="staff-fold" aria-expanded={!compact} aria-controls="staff-navigation" onClick={()=>setCompact(!compact)}>{compact?"Mostrar menú":"Plegar menú"}</button>
 {managerOpen&&user.roles.includes("manager")&&<details className="staff-context"><summary>Curso y nivel · {academicYear==="all"?"Todos los cursos":academicYear+"-"+(Number(academicYear)+1)} · {gradeOptions.find(g=>g.code===grade)?.label??"Todos los niveles"}</summary><fieldset className="admin-filters" aria-label="Contexto de trabajo docente"><legend>Contexto de trabajo</legend><label>Curso académico global<select value={academicYear} onChange={e=>setAcademicYear(e.target.value)}><option value="all">Todos los cursos</option>{Array.from(new Set([...availableYears,...(academicYear!=="all"?[Number(academicYear)]:[])])).sort((a,b)=>b-a).map(y=><option key={y} value={String(y)}>{y}-{y+1}</option>)}</select></label><label>Nivel educativo global<select value={grade} onChange={e=>setGrade(e.target.value)}><option value="">Todos los niveles</option>{gradeOptions.map(g=><option key={g.code} value={g.code}>{g.label}</option>)}</select></label><small>Filtra convocatorias y aplicación; el constructor utiliza el nivel al abrirse. Otros módulos conservan sus propios filtros.</small></fieldset></details>}</div><div className="teacher-workspace" data-compact={compact}>
 <button className="staff-menu" aria-expanded={menuOpen} aria-controls="staff-navigation" onClick={()=>setMenuOpen(!menuOpen)}>{menuOpen?"Cerrar menú":"Menú de gestión"}</button>
 <nav id="staff-navigation" className="manager-nav teacher-sidebar" data-open={menuOpen} aria-label="Herramientas de gestión">{["Inicio","Diseño de pruebas","Aplicación","Bibliotecas","Configuración pedagógica"].map(group=><div key={group} className="teacher-nav-group"><h3>{group}</h3>{managerModules.filter(m=>m[4]===group).map(([id,label,description,icon])=><button key={id} type="button" aria-current={managerPage===id?"page":undefined} className={id==="builder"?"manager-primary":undefined} title={description} onClick={()=>{showList(false);setManagerPage(id);setMenuOpen(false);document.getElementById("staff-work")?.focus()}}><span aria-hidden="true">{icon}</span>{label}</button>)}</div>)}</nav><div className="teacher-content" id="staff-work" tabIndex={-1}><div className="admin-breadcrumb">Gestión / {managerModules.find(m=>m[0]===managerPage)?.[1]}</div>{managerPage==="home"?<div className="teacher-dashboard"><h2>Preparar una prueba</h2><Desk owner={user.id} open={id=>{showList(id==="builder");setManagerPage(id)}}/><div className="teacher-task-grid">{(["guide","builder","convocations"] as const).map(key=>{const item=managerModules.find(m=>m[0]===key)!;return <button key={key} type="button" className="teacher-task" onClick={()=>{showList(false);setManagerPage(key)}}><span className="teacher-task-icon" aria-hidden="true">{item[3]}</span><strong>{item[1]}</strong><small>{item[2]}</small></button>})}</div><StarterBank navigate={setManagerPage}/>
 <h3>Banco de recursos</h3><div className="resource-links">
 {managerModules.filter(m=>m[4]==="Bibliotecas").map(([id,label])=><button type="button" key={id} onClick={()=>setManagerPage(id)}>{label}</button>)}
 </div></div>:managerPage==="assemble"?<Assemble open={()=>{showList(true);setManagerPage("builder")}}/>:managerPage==="plan"?<Plan next={()=>{setAcademicYear("all");setGrade("");setManagerPage("convocations")}}/>:managerPage==="guide"?<GuidedExam open={()=>setManagerPage("builder")}/>:managerPage==="inventory"?<ContentInventory/>:managerPage==="profiles"?<EvaluationProfiles userId={user.id}/>:managerPage==="released"?<ReleasedReview/>:(managerPage==="builder"||managerPage==="import")?<CompositeBuilder initialDrafts={draftList} key={managerPage} initialImport={managerPage==="import"} initialGrade={grade}/>:managerPage==="media"?<MediaLibrary/>:managerPage==="campaign"?<Campaigns/>:managerPage==="stimuli"?<Stimuli/>:managerPage==="bank"?<QuestionBank/>:managerPage==="rubrics"?<Rubrics/>:managerPage==="model"?<OpenModel/>:<Convocations userId={user.id} academicYear={academicYear} setAcademicYear={setAcademicYear} grade={grade} setGrade={setGrade}/>}</div></div></>:applicatorOpen&&user.roles.includes("applicator")?<><button onClick={()=>setApplicatorOpen(false)}>Volver al escritorio</button><ApplicatorDashboard academicYear={academicYear} setAcademicYear={setAcademicYear} grade={grade} setGrade={setGrade}/></>:correctorOpen&&user.roles.includes("corrector")?<><button onClick={()=>setCorrectorOpen(false)}>Volver al escritorio</button><CorrectionDashboard/></>:analysisOpen&&user.roles.some(r=>r==="analysis"||r==="leadership")?<><button onClick={()=>setAnalysisOpen(false)}>Volver al escritorio</button><AnalysisDashboard canWriteReferences={user.roles.includes("leadership")}/></>:reportsOpen&&user.roles.some(r=>r==="results"||r==="leadership")?<><button onClick={()=>setReportsOpen(false)}>Volver al escritorio</button><ReportsDashboard/></>:<ProfileMenu roles={user.roles} busy={busy} open={r=>void act(async()=>{
   await api("spaces/"+r);
   document.querySelector<HTMLElement>(".staff-session h1")?.focus();
   if(r==="manager"){setMenuOpen(false);setManagerOpen(true);setManagerPage("home")}
   else if(r==="applicator")setApplicatorOpen(true)
   else if(r==="corrector")setCorrectorOpen(true)
   else if(r==="analysis")setAnalysisOpen(true)
   else if(r==="results")setReportsOpen(true)
 })}/> }</>:<><h1>Acceso del profesorado</h1><button onClick={()=>{setActivation(!activation);setPassword("");setCode("")}}>{activation?"Volver a identificación":"Activar cuenta"}</button><form onSubmit={e=>{e.preventDefault();void act(async()=>{if(activation){await api("activate",{code,password});setActivation(false);setMessage("Cuenta activada. Identifíquese.")}else{await api("login",{idea_id:id,password});setUser(await api("me"))}})}}>{activation?<label>Código de activación<input required value={code} onChange={e=>setCode(e.target.value)}/></label>:<label>Identificador IdEA<input required autoComplete="username" value={id} onChange={e=>setId(e.target.value)}/></label>}<label>{activation?"Nueva contraseña propia":"Contraseña del simulador"}<input required type="password" minLength={activation?12:undefined} autoComplete={activation?"new-password":"current-password"} value={password} onChange={e=>setPassword(e.target.value)}/></label><p>No utilice su contraseña real de Séneca.</p><button disabled={busy}>{activation?"Activar":"Acceder"}</button></form></>}</div>
}

const profileGroups = [
 {title:"Profesorado de gestión", items:[
   ["manager","Gestor","Diseñar pruebas y organizar convocatorias."],
   ["analysis","Análisis","Interpretar los resultados por competencia."],
   ["results","Informes","Preparar informes para el centro."]
 ]},
 {title:"Profesorado aplicador y corrector",items:[
   ["applicator","Aplicador","Iniciar y supervisar pruebas asignadas."],
   ["corrector","Corrector","Revisar y calificar respuestas."]
 ]}
] as const;

function ProfileMenu({roles,busy,open}:{roles:string[],busy:boolean,open:(role:string)=>void}){
 const allowed = new Set(roles);
 if(allowed.has("leadership")){
   allowed.add("analysis");
   allowed.add("results");
 }
 const groups = profileGroups.map(group=>({
   title:group.title, items:group.items.filter(([id])=>allowed.has(id))
 })).filter(group=>group.items.length);
 return <nav className="profile-menu" aria-label="Escritorio docente">
   {!groups.length ? <p>No tienes perfiles habilitados. Consulta con la administración del centro.</p> : <>
     <p>{roles.includes("leadership")?"Dirección · ":""}Elige el espacio en el que quieres trabajar.</p>
     {groups.map(group=><section key={group.title} aria-label={group.title}>
       <h2>{group.title}</h2>
       {group.items.map(([id,title,description])=><article key={id}>
         <h3>{title}</h3>
         <p id={"task-"+id}>{description}</p>
         <button disabled={busy} aria-describedby={"task-"+id} onClick={()=>open(id)}>Abrir {title}<span aria-hidden="true"> →</span></button>
       </article>)}
     </section>)}
     <details><summary>Formación y ayuda</summary>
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
