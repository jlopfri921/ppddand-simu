import StudentPreflight from "./StudentPreflight";
import {useEffect,useRef,useState} from "react";
import {VisualView,type VisualStimulus} from "./VisualView";
import FillTable,{type PublicCell} from "./FillTable";
import Hotspot,{type Zone} from "./Hotspot";
import SequenceInteraction from "./SequenceInteraction";
import {TableView,type DataTable} from "./DataTables";
import {ChartView,type DataChart} from "./DataCharts";
import {GeometryView,ExpressionView,type Geometry,type MathExpression} from "./MathResources";
import ExamClock,{useExamClock} from "./ExamClock";
import Listening,{type ListeningPolicy} from "./Listening";
type Session={visual_template?:"classic"|"modern";center_name:string|null;purpose:"technical"|"simulation";individual_start:boolean;title:string;part:string;expires_at:string;position:number;duration_minutes:number};
type Answer={gaps?:string[]|null;choices?:number[]|null;choice:number|null;review:boolean;text?:string|null};
type Unit={listening?:ListeningPolicy;id:string;title:string;stimulus:VisualStimulus;question_ids:string[]};
type Exam={presentation?:{layout:"columns"|"stacked";density:"comfortable"|"compact";palette:"neutral"|"blue"|"high_contrast"};units?:Unit[];listening?:ListeningPolicy|null;timer?:{show_timer:boolean;show_progress:boolean;warning_minutes:number[]};stimulus:{text:string;geometries?:Geometry[];expressions?:MathExpression[];charts?:DataChart[];tables?:DataTable[];images?:{id:number;alt:string}[]};questions:{id:string;type:string;prompt:string;options:string[];option_images?:({id:number;alt:string}|null)[];image_id?:number;image_alt?:string;zones?:Zone[];table_headers?:string[];table_rows?:PublicCell[][];gap_count?:number;left_items?:string[];unit_id?:string;stimulus_text?:string}[];answers:Record<string,Answer>;submitted:boolean;server_now:string};
class StudentApiError extends Error{constructor(message:string,readonly status:number){super(message)}}
async function api(path:string,method="GET",body?:unknown){
 const r=await fetch("/api/student/"+path,{method,headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 if(!r.ok){const d=await r.json().catch(()=>({}));throw new StudentApiError(typeof d?.detail==="string"?d.detail:"Operación no disponible",r.status);}
 return r.json();
}
export default function Student({centerName=null,onLeaveRisk}:{centerName?:string|null;onLeaveRisk?:(risk:boolean)=>void}){
 const [accessInterrupted,setAccessInterrupted]=useState(false);
 const [readingSize,setReadingSize]=useState("normal"),[readingContrast,setReadingContrast]=useState(false),[readingStacked,setReadingStacked]=useState(false);
 const [session,setSession]=useState<Session|null>(null),[exam,setExam]=useState<Exam|null>(null),[form,setForm]=useState({convocation:"",username:"",password:""}),[ready,setReady]=useState(false),[index,setIndex]=useState(0),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[confirm,setConfirm]=useState(false),[serverNow,setServerNow]=useState<string|null>(null);
 const accessAlert=useRef<HTMLDivElement>(null)
 const [retryLoad,setRetryLoad]=useState(false)
 useEffect(()=>{
  if(!session&&!busy&&message&&accessAlert.current){
   accessAlert.current.focus({preventScroll:true})
   accessAlert.current.scrollIntoView({block:"center"})
  }
 },[message,busy,session])
 async function enter(retry=false){
  if(busy)return
  const {convocation,username}=form
  const password=form.password.trim()
  setMessage("")
  if(!retry){
   if(!/^SIM-[1-9][0-9]{0,8}$/.test(convocation))return setMessage("Revisa la convocatoria. Debe tener el formato SIM-123.")
   if(!/^SIM[1-9][0-9]{0,8}-[0-9]{2,10}$/.test(username))return setMessage("Revisa el usuario de la tarjeta. Debe tener el formato SIM123-01.")
   if(username.split("-")[0]!==convocation.replace("-",""))return setMessage("El usuario no corresponde a esta convocatoria. Copia los datos de una misma tarjeta.")
   if(!password)return setMessage("Escribe la contraseña de la tarjeta.")
   if(password.length<16||password.length>64)return setMessage("La longitud de la contraseña no es correcta. Copia la clave completa de la tarjeta.")
  }
  setBusy(true)
  let accepted=retry
  try{
   if(!retry){
    await api("login","POST",{convocation,username,password})
    accepted=true
   }
   await load()
   setRetryLoad(false)
  }catch(error){
   if(accepted){
    setRetryLoad(true)
    setMessage(error instanceof StudentApiError&&error.status===401
     ?"La tarjeta se aceptó, pero el navegador no mantiene la sesión. Comprueba las cookies de este sitio y avisa al profesorado. El tiempo puede estar corriendo."
     :"La tarjeta se aceptó, pero no se pudo cargar la prueba. Reintenta la carga y avisa al profesorado. El tiempo puede estar corriendo.")
   }else if(!(error instanceof StudentApiError)){
    setMessage("No se pudo conectar con el servidor. Comprueba la conexión y vuelve a intentarlo.")
   }else if(error.status===429){
    setMessage("Demasiados intentos. Espera un minuto antes de volver a entrar.")
   }else if(error.status===422){
    setMessage("El formato de los datos no es válido. Comprueba los tres campos de la tarjeta.")
   }else if(error.status===401||error.status===409){
    setMessage(error.message)
   }else{
    setMessage("El servidor no pudo comprobar la tarjeta. Avisa al profesorado.")
   }
  }finally{
   setForm(old=>({...old,password:""}))
   setBusy(false)
  }
 }
 async function load(){const s=await api("me");const x=await api("exam");setSession(s);setExam(x);setServerNow(x.server_now);setIndex(0);setAccessInterrupted(false)}
 useEffect(()=>{load().catch(()=>{})},[]);
 const remaining=useExamClock(session?.expires_at??null,serverNow,Boolean(exam?.submitted));
 const [clockSync,setClockSync]=useState<"ok"|"retrying"|"unavailable">("ok");
 useEffect(()=>{
  if(!session||exam?.submitted||accessInterrupted)return;
  let cancelled=false,inFlight=false;
  async function sync(){
    if(cancelled||inFlight)return;
    inFlight=true;
    try{
      const d=await api("heartbeat","POST",{});
      if(!Number.isFinite(Date.parse(d.expires_at))||!Number.isFinite(Date.parse(d.server_now))||!Number.isFinite(d.duration_minutes)||d.duration_minutes<=0)throw Error("Datos temporales no válidos");
      if(cancelled)return;
      setSession(old=>old?{...old,expires_at:d.expires_at,duration_minutes:d.duration_minutes}:old);
      setServerNow(d.server_now);setClockSync("ok");
    }catch(e){if(!cancelled){setClockSync("unavailable");if(e instanceof StudentApiError&&e.status===401)setAccessInterrupted(true)}}
    finally{inFlight=false}
  }
  setClockSync("retrying");void sync();
  const t=setInterval(()=>void sync(),10000);
  const onOnline=()=>{setClockSync("retrying");void sync()};
  window.addEventListener("online",onOnline);
  const onVisible=()=>{if(document.visibilityState==="visible")void sync()};
  document.addEventListener("visibilitychange",onVisible);
  return()=>{cancelled=true;clearInterval(t);window.removeEventListener("online",onOnline);document.removeEventListener("visibilitychange",onVisible)}
 },[session?.position,session?.title,session?.part,exam?.submitted,accessInterrupted]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn()}catch(e){if(e instanceof StudentApiError&&e.status===401&&session&&!exam?.submitted)setAccessInterrupted(true);setMessage(e instanceof Error?e.message:"Error de conexión")}finally{setBusy(false)}}
 async function save(id:string,a:Answer){await api("answers/"+encodeURIComponent(id),"PUT",a);setExam(x=>x?{...x,answers:{...x.answers,[id]:a}}:x);setMessage("Respuesta guardada")}
 const [draftText,setDraftText]=useState("");
 const [draftGaps,setDraftGaps]=useState<string[]>([]);
 const q=exam?.questions[index],a=q?exam?.answers[q.id]??{choice:null,review:false}:{choice:null,review:false};
 useEffect(()=>{setDraftText(a.text??"")},[q?.id,a.text]);
 useEffect(()=>{setDraftGaps((q?.type==="cloze"||q?.type==="table_fill")?Array.from({length:q.gap_count??0},(_,i)=>a.gaps?.[i]??""):[])},[q?.id,a.gaps]);
 const answered=(id:string)=>exam?.answers[id]?.choice!=null||Boolean(exam?.answers[id]?.choices?.some(v=>v>=0))||Boolean(exam?.answers[id]?.gaps?.some(v=>v.trim()))||Boolean(exam?.answers[id]?.text?.trim());
 const unit=exam?.units?.find(u=>u.id===q?.unit_id);
 const dirty=(q?.type==="cloze"||q?.type==="table_fill")?draftGaps.some((v,i)=>v!==(a.gaps?.[i]??"")):Boolean(q&&q.type!=="hotspot"&&q.type!=="ordering"&&q.type!=="matching"&&q.type!=="true_false"&&q.type!=="single_choice"&&q.type!=="multiple_choice"&&draftText!==(a.text??""));
 const [autoSaveError,setAutoSaveError]=useState(false);
 const [offline,setOffline]=useState(()=>!navigator.onLine);
 const [reconnectRevision,setReconnectRevision]=useState(0);
 const savedAnswer=exam?.answers[q?.id??""];
 useEffect(()=>{setAutoSaveError(false)},[q?.id,draftText,draftGaps]);
 useEffect(()=>{
  const disconnect=()=>setOffline(true);
  const retry=()=>{setOffline(false);if(dirty&&ready&&remaining>0&&!exam?.submitted){setAutoSaveError(false);setReconnectRevision(v=>v+1)}};
  window.addEventListener("offline",disconnect);
  window.addEventListener("online",retry);
  return()=>{window.removeEventListener("offline",disconnect);window.removeEventListener("online",retry)};
 },[autoSaveError,dirty,ready,remaining>0,exam?.submitted]);
 useEffect(()=>{
  if(!session||!exam||exam.submitted||accessInterrupted||!ready||!q||!dirty||busy||remaining===0||autoSaveError)return;
  // Numeric input may be incomplete while typing; keep explicit validation on manual save.
  if(q.type==="numeric"||offline||!navigator.onLine)return;
  const timer=window.setTimeout(()=>{
   const payload:Answer=(q.type==="cloze"||q.type==="table_fill")
    ?{...a,choice:null,text:null,choices:null,gaps:[...draftGaps]}
    :{...a,choice:null,text:draftText};
   setBusy(true);
   void save(q.id,payload).then(()=>setAutoSaveError(false)).catch(error=>{
    if(error instanceof StudentApiError&&error.status===401)setAccessInterrupted(true);
    setAutoSaveError(true);setMessage("");
   }).finally(()=>setBusy(false));
  },1500);
  return()=>window.clearTimeout(timer);
 },[offline,accessInterrupted,session?.position,session?.title,session?.part,exam?.submitted,ready,q?.id,dirty,busy,remaining>0,autoSaveError,draftText,draftGaps,savedAnswer,reconnectRevision]);
 const leaveRisk=Boolean(session&&exam&&!exam.submitted&&remaining>0&&(dirty||busy));
 useEffect(()=>{onLeaveRisk?.(leaveRisk);return()=>onLeaveRisk?.(false)},[leaveRisk,onLeaveRisk]);
 useEffect(()=>{
  if(!leaveRisk)return;
  const warn=(event:BeforeUnloadEvent)=>{event.preventDefault();event.returnValue=""};
  window.addEventListener("beforeunload",warn);
  return()=>window.removeEventListener("beforeunload",warn);
 },[leaveRisk]);
 const classic=session?.visual_template==="classic";
 const total=exam?.questions.length??0;
 const completed=exam?.questions.filter(item=>answered(item.id)).length??0;
 const marked=exam?.questions.filter(item=>exam.answers[item.id]?.review).length??0;
 function navigateQuestion(next:number){
  if(busy||dirty||!exam||exam.submitted||remaining===0||next<0||next>=total)return;
  if(next===index&&!confirm){questionHeading.current?.focus();return}
  setMessage("");focusQuestion.current=true;setConfirm(false);setIndex(next);
 }
 function navigateByStatus(kind:"pending"|"review"){
  if(!exam||!total)return;
  const next=Array.from({length:total},(_,i)=>(index+i+1)%total).find(i=>kind==="pending"?!answered(exam.questions[i].id):Boolean(exam.answers[exam.questions[i].id]?.review));
  if(next!==undefined)navigateQuestion(next);
 }
 const questionHeading=useRef<HTMLHeadingElement>(null);
 const deliveryHeading=useRef<HTMLHeadingElement>(null);
 const focusQuestion=useRef(false);
 useEffect(()=>{if(ready&&!confirm&&focusQuestion.current){questionHeading.current?.focus();focusQuestion.current=false}},[index,ready,confirm]);
 useEffect(()=>{if(confirm)deliveryHeading.current?.focus()},[confirm]);
 const submitLock=useRef(false);
 const [deliveryAccepted,setDeliveryAccepted]=useState(false);
 useEffect(()=>{if(!confirm)setDeliveryAccepted(false)},[confirm]);
 async function deliver(){
  if(submitLock.current||busy||dirty||!deliveryAccepted||!confirm||!exam||exam.submitted||remaining===0)return;
  submitLock.current=true;
  try{await act(async()=>{
   try{const result=await api("submit","POST",{});if(result.submitted!==true)throw Error("Entrega no confirmada");}
   catch{try{const status=await api("exam");if(status.submitted!==true)throw Error();}catch{throw Error("No se pudo confirmar la entrega. No cierres esta página; reintenta o avisa al profesorado.");}}
   setExam(x=>x?{...x,submitted:true}:x);setConfirm(false);setMessage("Entrega confirmada por el servidor");
  })}finally{submitLock.current=false}
 }
 const editing=ready&&session&&exam&&!exam.submitted&&!accessInterrupted&&remaining>0;
 const pending=editing&&dirty;
 const notice=editing&&offline
  ?(dirty?"Sin conexión. Hay cambios sin guardar. Mantén esta página abierta y avisa al profesor.":"Sin conexión. Mantén esta página abierta y avisa al profesor.")
  :pending&&busy?"Guardando respuesta…"
  :pending&&autoSaveError&&!message?"No se pudo guardar automáticamente. Tu borrador sigue en esta pantalla. Reintenta el guardado."
  :pending&&(!message||message==="Respuesta guardada")
   ?(q?.type==="numeric"?"Resultado pendiente. Pulsa «Guardar resultado».":"Cambios sin guardar. Espera la confirmación antes de salir.")
   :message;
 const summary=<dl className="student-summary"><div><dt>Respondidas</dt><dd>{completed}</dd></div><div><dt>Pendientes</dt><dd>{total-completed}</dd></div><div><dt>Marcadas para revisión</dt><dd>{marked}</dd></div></dl>;
 return <div className={"admin student-space "+(session?.visual_template==="classic"?"student-template-classic":"student-template-modern")} data-template={session?.visual_template==="classic"?"classic":"modern"} data-reading-size={readingSize} data-layout={readingStacked?"stacked":exam?.presentation?.layout??"columns"} data-density={exam?.presentation?.density??"comfortable"} data-palette={readingContrast?"high_contrast":exam?.presentation?.palette??"neutral"}><header className="student-identity"><p><strong>{session?.center_name?.trim()||centerName?.trim()||"Simulador del centro"}</strong></p><h2>Simulador de pruebas de diagnóstico</h2><p>Entorno de entrenamiento · No es una prueba oficial de la Junta de Andalucía.</p>{session&&<p><strong>{session.purpose==="simulation"?"SIMULACRO EDUCATIVO":"ENSAYO TÉCNICO · SOLO DATOS FICTICIOS"}</strong></p>}</header><details className="student-reading-settings"><summary>Opciones de lectura y accesibilidad</summary><fieldset><legend>Presentación de la prueba</legend><label>Tamaño del texto<select value={readingSize} onChange={e=>setReadingSize(e.target.value)}><option value="normal">Normal</option><option value="large">Grande</option><option value="extra">Muy grande</option></select></label><label className="role-option"><input type="checkbox" checked={readingContrast||exam?.presentation?.palette==="high_contrast"} disabled={exam?.presentation?.palette==="high_contrast"} onChange={e=>setReadingContrast(e.target.checked)}/>Contraste elevado</label><label className="role-option"><input type="checkbox" checked={readingStacked||exam?.presentation?.layout==="stacked"} disabled={exam?.presentation?.layout==="stacked"} onChange={e=>setReadingStacked(e.target.checked)}/>Mostrar estímulo y preguntas en una columna</label><button type="button" onClick={()=>{setReadingSize("normal");setReadingContrast(false);setReadingStacked(false)}}>Restablecer presentación</button><p>Estas opciones solo cambian la presentación. No modifican las respuestas, el tiempo ni las instrucciones de la prueba.</p></fieldset></details><p role="status" className={editing&&(offline||dirty)?"student-save-warning":undefined}>{session&&exam?notice:null}</p>{!session||!exam?<><article className="student-instructions" aria-labelledby="student-before-title"><h3 id="student-before-title">Antes de acceder</h3><ol><li>Ten preparada la tarjeta facilitada por el profesorado.</li><li>Comprueba la conexión, el teclado y, si procede, el sonido.</li><li>Espera la indicación del profesorado antes de acceder.</li></ol><p><strong>Importante:</strong> el tiempo puede comenzar con la apertura de la convocatoria o con el primer acceso autorizado. Leer estas instrucciones no inicia por sí mismo tu sesión ni detiene un reloj que ya esté en marcha.</p><details><summary>Cómo realizar la prueba</summary><ul><li>Lee los textos, imágenes y demás estímulos antes de responder.</li><li>Guarda las respuestas escritas antes de cambiar de pregunta.</li><li>Marca las preguntas que quieras revisar antes de entregar.</li><li>Si tienes un problema técnico, avisa al profesorado. Volver a entrar no reinicia el tiempo.</li></ul></details></article><StudentPreflight/><form className="student-access" aria-label="Acceso al simulacro" aria-describedby="student-access-help" aria-busy={busy} noValidate onSubmit={e=>{e.preventDefault();void enter()}}><h3>Acceso con la tarjeta del simulacro</h3><p id="student-access-help">Introduce los tres datos de tu tarjeta. Si no la tienes, solicita ayuda al profesorado. El acceso autorizado puede iniciar el tiempo de la prueba.</p><label>Convocatoria<input name="convocation" autoComplete="off" autoCapitalize="characters" spellCheck={false} required maxLength={24} pattern="SIM-[1-9][0-9]{0,8}" placeholder="SIM-123" disabled={busy} value={form.convocation} onChange={e=>setForm({...form,convocation:e.target.value.trim().toUpperCase()})}/></label><label>Usuario ficticio<input name="username" autoComplete="off" autoCapitalize="characters" spellCheck={false} required maxLength={23} pattern="SIM[1-9][0-9]{0,8}-[0-9]{2,10}" placeholder="SIM123-01" disabled={busy} value={form.username} onChange={e=>setForm({...form,username:e.target.value.trim().toUpperCase()})}/></label><label>Contraseña de la tarjeta<input name="password" required type="password" autoComplete="off" minLength={16} maxLength={64} disabled={busy} value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/></label><p>No introduzcas datos ni contraseñas reales de Séneca.</p>{message&&<div ref={accessAlert} role="alert" tabIndex={-1} style={{padding:"14px 16px",margin:"12px 0",border:"2px solid #ac351d",borderRadius:8,background:"#fff1eb",color:"#782311",lineHeight:1.5}}><strong>No se ha podido entrar</strong><div>{message}</div>{retryLoad&&<button type="button" disabled={busy} onClick={()=>void enter(true)}>Reintentar carga</button>}</div>}<button type="submit" disabled={busy}>{busy?"Comprobando acceso…":"Acceder a la prueba"}</button></form></>:<>
 <div className="session-tools"><div className="student-exam-bar"><div><h3>{session.title} · {session.part}</h3><p>Participante {session.position}</p>{!exam.submitted&&clockSync!=="ok"&&<p role="status">{clockSync==="retrying"?"Sincronizando tiempo con el servidor…":"No se pudo sincronizar el reloj. El tiempo mostrado es orientativo; avisa al profesorado. La prueba no se pausa automáticamente."}</p>}</div>{!classic&&<ExamClock seconds={remaining} duration={session.duration_minutes} showTimer={exam.timer?.show_timer} showProgress={exam.timer?.show_progress} warnings={exam.timer?.warning_minutes} closed={exam.submitted}/>}</div>
 <button disabled={busy||(dirty&&!exam.submitted&&remaining>0)} onClick={()=>void act(async()=>{await api("logout","POST",{});setSession(null);setExam(null);setReady(false);setConfirm(false);setReadingSize("normal");setReadingContrast(false);setReadingStacked(false)})}>Salir de la sesión</button></div>
 {accessInterrupted?<article className="student-finish" role="alert"><h3>Acceso interrumpido</h3><p>El servidor ya no autoriza esta sesión. Puede deberse a una suspensión, bloqueo, cierre o vencimiento. Avisa al profesorado antes de volver a acceder.</p><p>Las respuestas confirmadas permanecen guardadas. Los cambios no confirmados pueden perderse al recuperar la sesión.</p><button type="button" disabled={busy} onClick={()=>{if(dirty&&!window.confirm("Los cambios no guardados pueden perderse. ¿Volver al acceso?"))return;setSession(null);setExam(null);setReady(false);setConfirm(false);setAccessInterrupted(false);setMessage("Introduce de nuevo la tarjeta cuando el profesorado autorice el acceso.");setForm(old=>({...old,password:""}))}}>Volver al acceso con tarjeta</button></article>:exam.submitted?<article className="student-finish"><h3>Prueba entregada</h3><p>No se admiten cambios. Ya puedes salir de la sesión cuando te lo indique el profesorado.</p>{summary}</article>:remaining===0?<article className="student-finish"><h3>Tiempo agotado</h3><p>Las respuestas guardadas permanecen en el servidor. El servidor gestiona el cierre por vencimiento.</p>{summary}{dirty&&<p>Los cambios que no se guardaron antes del vencimiento no están incluidos.</p>}</article>:!ready?<article className="student-instructions"><h3>Instrucciones de tu convocatoria</h3><p><strong>Duración asignada: {session.duration_minutes} minutos.</strong> El reloj ya está en marcha. {session.individual_start?"El tiempo comienza con tu primer acceso autorizado.":"El tiempo comienza al abrir la convocatoria."}</p><ul><li>Lee los estímulos y responde según el tipo de pregunta.</li><li>Guarda las respuestas escritas antes de cambiar de pregunta.</li><li>Puedes navegar y marcar preguntas para revisarlas antes de entregar.</li><li>Si falla la conexión, avisa al profesorado. Volver a entrar no reinicia el tiempo.</li><li>No incluyas datos personales. Comprueba que puedes leer el texto y usar el teclado o el ratón.</li></ul><p>La entrega es definitiva. Si necesitas ayuda, consulta al aplicador.</p><p>El botón siguiente abre las preguntas; no reinicia ni amplía el tiempo asignado.</p><button type="button" onClick={()=>{focusQuestion.current=true;setReady(true)}}>Ir a las preguntas</button></article>:q&&<>
 {classic&&<details className="classic-statistics" open><summary>Estadísticas de la prueba</summary><div className="classic-statistics-grid">{[{label:"Contestadas",value:completed},{label:"Sin contestar",value:total-completed},{label:"Pendientes de revisar",value:marked}].map(s=><div key={s.label}><label>{s.label}: {s.value}/{total}<progress max={Math.max(total,1)} value={s.value}/></label></div>)}</div><button disabled={busy||dirty||!marked} onClick={()=>navigateByStatus("review")}>Revisar marcadas</button><button disabled={busy||dirty} onClick={()=>setConfirm(true)}>Finalizar</button></details>}
 {exam.listening&&<Listening policy={exam.listening} prefix="/api/student/listening/"/>}<div className="student-workspace"><article className="student-stimulus"><h3>Estímulo</h3><p style={{whiteSpace:"pre-wrap"}}>{exam.stimulus.text}</p>{exam.stimulus.geometries?.map((g,i)=><GeometryView key={i} g={g}/>)}{exam.stimulus.expressions?.map((e,i)=><ExpressionView key={i} e={e}/>)}{exam.stimulus.charts?.map((c,i)=><ChartView key={i} chart={c}/>)}{exam.stimulus.tables?.map((t,i)=><TableView key={i} table={t}/>)}{exam.stimulus.images?.map(i=><figure key={i.id} style={{margin:"1rem 0"}}><img src={"/api/student/images/"+i.id+"/content"} alt={i.alt} style={{maxWidth:"100%",height:"auto"}}/></figure>)}{unit&&<><h3>{unit.title}</h3>{unit.stimulus.text&&<p style={{whiteSpace:"pre-wrap"}}>{unit.stimulus.text}</p>}<VisualView stimulus={unit.stimulus} student/>{unit.listening&&<Listening key={unit.id} policy={unit.listening} prefix={"/api/student/units/"+unit.id+"/listening/"}/>}</>}</article><article className="student-question">{q.stimulus_text&&<p style={{whiteSpace:"pre-wrap"}}>{q.stimulus_text}</p>}<h3 ref={questionHeading} tabIndex={-1}>Pregunta {index+1} de {exam.questions.length}</h3>{q.type!=="cloze"&&<p>{q.prompt}</p>}{q.type==="table_fill"?<fieldset disabled={busy}><legend>Completa las celdas</legend><FillTable headers={q.table_headers??[]} rows={q.table_rows??[]} values={draftGaps} onChange={(i,v)=>setDraftGaps(old=>old.map((a,j)=>j===i?v:a))}/><button disabled={busy||!dirty} onClick={()=>void act(()=>save(q.id,{...a,choice:null,text:null,choices:null,gaps:draftGaps}))}>Guardar tabla</button></fieldset>:q.type==="hotspot"?<Hotspot src={"/api/student/images/"+q.image_id+"/content"} alt={q.image_alt??""} zones={q.zones??[]} value={a.choice} disabled={busy} onChange={i=>void act(()=>save(q.id,{...a,choice:i}))}/>:q.type==="numeric"?<fieldset disabled={busy}><legend>Introduce el resultado numérico</legend><label>Resultado<input inputMode="decimal" maxLength={32} value={draftText} onChange={e=>setDraftText(e.target.value)}/></label><p>Utiliza coma o punto decimal, sin separadores de miles.</p><button disabled={busy||!dirty} onClick={()=>void act(()=>save(q.id,{...a,choice:null,text:draftText}))}>Guardar resultado</button></fieldset>:q.type==="cloze"?<fieldset disabled={busy}><legend>Completa los huecos del texto</legend><p style={{whiteSpace:"pre-wrap"}}>{q.prompt.split("___").map((part,i)=><span key={i}>{part}{i<(q.gap_count??0)&&<input aria-label={"Hueco "+(i+1)} maxLength={200} value={draftGaps[i]??""} onChange={e=>setDraftGaps(old=>old.map((v,j)=>j===i?e.target.value:v))} style={{width:"10em",display:"inline-block",margin:"0 .3em"}}/>}</span>)}</p><button disabled={busy||!dirty} onClick={()=>void act(()=>save(q.id,{...a,choice:null,text:null,choices:null,gaps:draftGaps}))}>Guardar huecos</button></fieldset>:(q.type==="ordering"||q.type==="matching")?<SequenceInteraction key={q.id} options={q.options} labels={q.type==="matching"?(q.left_items??[]):q.options.map((_,i)=>"Posición "+(i+1))} value={a.choices} disabled={busy} onChange={choices=>void act(()=>save(q.id,{...a,choice:null,text:null,choices}))}/>:q.type==="multiple_choice"?<fieldset disabled={busy}><legend>Selecciona todas las respuestas correctas</legend>{q.options.map((o,i)=><label className="role-option" key={i}><input type="checkbox" checked={(a.choices??[]).includes(i)} onChange={e=>void act(()=>save(q.id,{...a,choice:null,text:null,choices:e.target.checked?[...(a.choices??[]),i]:(a.choices??[]).filter(j=>j!==i)}))}/><span style={{minWidth:0,display:"flex",flexDirection:"column",gap:8}}>{o}{q.option_images?.[i]&&<img src={"/api/student/images/"+q.option_images[i]!.id+"/content"} alt={q.option_images[i]!.alt} style={{display:"block",maxWidth:"100%",height:"auto",maxHeight:320,objectFit:"contain",objectPosition:"left"}}/>}</span></label>)}</fieldset>:(q.type==="single_choice"||q.type==="true_false")?<fieldset disabled={busy}><legend>{q.type==="true_false"?"Indica si la afirmación es verdadera o falsa":"Selecciona una respuesta"}</legend>{q.options.map((o,i)=><label className="role-option" key={i}><input type="radio" name={q.id} checked={a.choice===i} onChange={()=>void act(()=>save(q.id,{...a,choice:i}))}/><span style={{minWidth:0,display:"flex",flexDirection:"column",gap:8}}>{o}{q.option_images?.[i]&&<img src={"/api/student/images/"+q.option_images[i]!.id+"/content"} alt={q.option_images[i]!.alt} style={{display:"block",maxWidth:"100%",height:"auto",maxHeight:320,objectFit:"contain",objectPosition:"left"}}/>}</span></label>)}</fieldset>:<><label>Respuesta escrita<textarea disabled={busy} maxLength={8000} value={draftText} onChange={e=>setDraftText(e.target.value)}/></label><p>{draftText.length}/8000 · {dirty?"Cambios sin guardar":"Sin cambios pendientes"}</p><button disabled={busy||!dirty} onClick={()=>void act(()=>save(q.id,{...a,choice:null,text:draftText}))}>Guardar respuesta escrita</button></>}<button disabled={busy} onClick={()=>void act(async()=>{await save(q.id,{...a,choice:null,text:null,choices:null,gaps:null});setDraftText("");setDraftGaps(Array.from({length:q.gap_count??0},()=>""))})}>Borrar respuesta</button> <button disabled={busy||dirty} aria-pressed={a.review} onClick={()=>void act(()=>save(q.id,{...a,review:!a.review}))}>{a.review?"Quitar marca":"Marcar para revisión"}</button></article></div>
 {Boolean(exam.units?.length)&&<nav aria-label="Unidades">{exam.units?.map(u=><button key={u.id} disabled={busy||dirty} aria-current={unit?.id===u.id?"step":undefined} onClick={()=>{const n=exam.questions.findIndex(q=>q.unit_id===u.id);if(n>=0)navigateQuestion(n)}}>{u.title} · {u.question_ids.filter(answered).length}/{u.question_ids.length}</button>)}</nav>}<div className="student-navigation"><h3>{classic?"Índice de preguntas":"Estado de las preguntas"}</h3><p className="student-nav-legend">✓ Respondida · ○ Pendiente · ⚑ Para revisar</p>{dirty&&<p role="status">{autoSaveError?"Autoguardado no confirmado. Usa el botón de guardar para reintentar o recupera la conexión sin cerrar esta pantalla.":q.type==="numeric"?"Guarda el resultado numérico cuando termines.":busy?"Guardando respuesta…":"Cambios pendientes de autoguardado."}</p>}<p>{unit?`Unidad: ${unit.title} · ${unit.question_ids.filter(answered).length}/${unit.question_ids.length} respondidas`:`Pregunta ${index+1} de ${total}`}</p><div className="student-step-controls"><button type="button" disabled={busy||dirty||completed===total} onClick={()=>navigateByStatus("pending")}>Ir a la siguiente pendiente</button><button type="button" disabled={busy||dirty||!marked} onClick={()=>navigateByStatus("review")}>Ir a la siguiente marcada</button></div>{dirty&&<p role="status">Guarda la respuesta actual antes de navegar, salir, marcar para revisión o entregar.</p>}<nav aria-label="Preguntas">{exam.questions.map((item,i)=>{const done=answered(item.id),marked=!!exam.answers[item.id]?.review;return <button key={item.id} className={done?"question-answered":"question-pending"} data-review={marked} disabled={busy||dirty} aria-label={`Pregunta ${i+1}, ${done?"respondida":"pendiente"}${marked?", marcada para revisión":""}`} aria-current={index===i?"step":undefined} onClick={()=>navigateQuestion(i)}>{i+1} {done?"✓":"○"}{marked?" ⚑":""}</button>})}</nav></div><div className="student-step-controls"><button disabled={busy||dirty||index===0} onClick={()=>navigateQuestion(index-1)}>Anterior</button> <button disabled={busy||dirty||index===exam.questions.length-1} onClick={()=>navigateQuestion(index+1)}>Siguiente</button></div>
 <p>{exam.questions.filter(item=>answered(item.id)).length} de {exam.questions.length} respondidas</p><button disabled={busy||dirty} onClick={()=>setConfirm(true)}>Entregar prueba</button>{confirm&&<article className="student-finish" aria-label="Confirmación de entrega"><h3 ref={deliveryHeading} tabIndex={-1}>Revisa antes de entregar</h3>{summary}<p>La entrega es definitiva, incluso si hay preguntas sin responder. Las marcas de revisión pueden coincidir con preguntas respondidas o pendientes.</p>{completed<total&&<p><strong>Atención: quedan {total-completed} preguntas sin responder.</strong></p>}{marked>0&&<p>Hay {marked} preguntas marcadas para revisión.</p>}<label className="role-option"><input type="checkbox" checked={deliveryAccepted} disabled={busy} onChange={e=>setDeliveryAccepted(e.target.checked)}/>Confirmo que deseo finalizar y que no podré modificar mis respuestas.</label><button type="button" disabled={busy||dirty||!deliveryAccepted} onClick={()=>void deliver()}>{busy?"Comprobando entrega…":"Confirmar entrega definitiva"}</button> <button disabled={busy} onClick={()=>{focusQuestion.current=true;setConfirm(false)}}>Continuar prueba</button></article>}</>}
 {classic&&<details className="classic-clock" open><summary>Tiempo de la prueba</summary><ExamClock seconds={remaining} duration={session.duration_minutes} showTimer={exam.timer?.show_timer} showProgress={exam.timer?.show_progress} warnings={exam.timer?.warning_minutes} closed={exam.submitted}/></details>}
 </>}</div>
}
