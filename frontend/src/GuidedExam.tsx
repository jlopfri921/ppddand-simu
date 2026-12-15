import {request} from "./Workbench"
import {useState,useEffect,useRef} from "react"

const foreign=["1.1 · Comprender textos","2.2 · Redactar textos"]
const subjects={
 MAT:["1.1 · Interpretar problemas","1.3 · Obtener soluciones","2.1 · Comprobar soluciones","8.1 · Comunicar razonamientos"],
 LEN:["2.1 · Comprensión oral","4.1 · Comprensión escrita","5.1 · Planificar y redactar"],
 ENG:foreign,FRA:foreign
}
type Subject=keyof typeof subjects
const fresh=()=>({prompt:"",kind:"single_choice",answers:["","",""],correct:0,criterion:"",skill:"",knowledge:"",process:"",extra:[] as string[],levels:["No hay evidencia pertinente.","",""]})
type Item=ReturnType<typeof fresh>
type Guide={subject:Subject;title:string;text:string;minutes:number;visual:string;items:Item[];pos:number;step:number}
const names={MAT:"Matemáticas",LEN:"Lengua castellana",ENG:"Inglés",FRA:"Francés"}
type Sample=[string,string,string,string[],number,string,string,string]
const examples:Record<Subject,Sample[]>={
 MAT:[
 ["Una visita al museo","Una clase de 24 estudiantes visita un museo. Cada entrada cuesta 3 €. El grupo dispone de 80 € para las entradas.","¿Cuánto cuestan todas las entradas?",["27 €","72 €","80 €"],1,"¿Basta el presupuesto? Justifica tu respuesta y calcula cuánto sobra o falta.","Obtiene 72 € pero no explica el saldo.","Explica que 24 × 3 = 72 € y que sobran 80 − 72 = 8 €."],
 ["El depósito del huerto","El lunes hay 180 litros en un depósito. Cada día de riego se gastan 25 litros. No se repone agua.","¿Cuántos litros quedan tras tres días de riego?",["105","155","75"],0,"¿Se puede regar ocho días completos? Explica el resultado.","Calcula el consumo de ocho días o los días posibles, sin comparar.","Compara 200 litros con 180 y explica que faltan 20 litros para ocho días."]
 ],
 LEN:[
 ["El patio lector","Aunque el patio tenía bancos de sobra, en junio nadie leía allí. Al instalar toldos sobre dos bancos, la biblioteca volvió a prestar libros durante el recreo. Ahora hay lista de espera para sentarse a la sombra.","¿Qué explica mejor el cambio de hábitos?",["La biblioteca cerró en junio.","Se añadieron bancos.","Los toldos hicieron más cómodo leer."],2,"Prepara un esquema de dos ideas y redacta una propuesta al consejo escolar para mejorar el patio. Apóyate en el texto.","Propone una mejora, pero falta el esquema o una evidencia del texto.","Presenta dos ideas ordenadas y una propuesta formal que relaciona la sombra con el aumento de lectores."],
 ["Radio en el recreo","El equipo de radio grabará los miércoles en la biblioteca. Las propuestas se entregan el lunes anterior. Cada grupo dispone de dos minutos y debe citar el origen de sus datos.","¿Cuál es la finalidad del aviso?",["Explicar cómo participar.","Narrar una grabación.","Recomendar una emisora."],0,"Esboza dos ideas y redacta una invitación a otro grupo para participar. Incluye plazo y condiciones.","Incluye solo el plazo o parte de las condiciones.","Organiza dos ideas y redacta una invitación clara con el lunes, el límite de dos minutos y la cita de fuentes."]
 ],
 ENG:[
 ["The bike club","On Saturday our bike club meets at the station at 9 am. Bring water and a helmet. If it rains, we will meet at the sports centre instead.","Where will the group meet if it rains?",["At the station","At the sports centre","At school"],1,"Write a short message to a friend. Tell them when to meet, what to bring and what happens if it rains.","Comunica al menos un dato correcto en inglés, pero omite información necesaria.","Redacta un mensaje comprensible en inglés con día, hora, agua, casco y punto de encuentro si llueve."],
 ["A book swap","Bring a book to school on Friday. Leave it in room 12 before lunch. After lunch, choose a different book to take home. No money is needed.","What can you do after lunch?",["Buy a book","Leave a book","Choose another book"],2,"Write a short invitation in English explaining when, where and how the exchange works.","Escribe una invitación parcial con algún dato correcto.","Invita con claridad, indica el viernes y el aula 12 y distingue la entrega antes de comer y la recogida posterior."]
 ],
 FRA:[
 ["Au marché","Samedi, Léa va au marché à vélo. Elle retrouve Sami devant la mairie à dix heures. Ils achètent des pommes pour préparer une tarte.","Pourquoi achètent-ils des pommes ?",["Pour faire une tarte.","Pour faire du jus.","Pour le déjeuner à l’école."],0,"Écris un message à un ami pour l’inviter. Indique le jour, l’heure, le lieu du rendez-vous et le projet.","Produce un mensaje breve en francés con información incompleta.","Invita en francés e indica el sábado a las diez, delante del ayuntamiento, para comprar manzanas y hacer una tarta."],
 ["Le cinéma du quartier","Le film commence à 18 heures. Les élèves entrent gratuitement avec leur carte. Le groupe se retrouve devant le cinéma à 17 h 45.","Que faut-il apporter pour entrer gratuitement ?",["Un billet de train","La carte scolaire","Une photo"],1,"Écris un rappel en français pour ta classe. Précise le rendez-vous, le début du film et le document nécessaire.","Menciona en francés un horario correcto o la tarjeta.","Distingue en francés la cita a las 17 h 45 delante del cine, el comienzo a las 18 h y la tarjeta escolar."]
 ]}
function sample(subject:Subject,index:number,visual:string,blank=false):Guide{
 const [name,text,prompt,answers,correct,writing,partial,full]=examples[subject][index]
 const math=subject==="MAT",criteria=subjects[subject]
 return {subject,visual,minutes:30,pos:0,step:0,title:blank?"":name,text:blank?"":text,
 items:blank?[fresh()]:[
  {...fresh(),prompt,answers,correct,criterion:criteria[subject==="LEN"||math?1:0],skill:math?"Calcular cantidades en contexto":"Comprender el sentido de un texto",process:math?"Aplicar":"Interpretar"},
  {...fresh(),kind:"open_text",prompt:writing,criterion:criteria[criteria.length-1],skill:math?"Justificar una solución":"Redactar un texto adecuado al destinatario",process:math?"Razonar y justificar":"Redactar",levels:["No aporta una respuesta pertinente.",partial,full]}
 ]}
}

type Bundle=Guide & {parts?:Guide[];activePart?:number}
function validBundle(c:Bundle){
 if(!compatible(c))return false
 if(c.parts===undefined)return true
 if(!Array.isArray(c.parts)||![2,6].includes(c.parts.length)||!Number.isInteger(c.activePart)||!c.parts[c.activePart!])return false
 const codes=c.parts.map(x=>x?.subject)
 return c.parts.every((x,i)=>compatible(x)&&x.minutes===30&&x.subject===codes[i^1])&&c.minutes===30&&c.subject===codes[c.activePart!]&&
  (codes.length===2||codes.includes("MAT")&&codes.includes("LEN")&&(codes.includes("ENG")||codes.includes("FRA")))
}
const readyPart=(g:Guide)=>g.title.trim()&&g.text.trim()&&g.items.every(complete)
function complete(x:Item){
 return !!x.prompt.trim()&&!!x.criterion&&!!x.skill.trim()&&(x.kind==="open_text"?x.levels.every(v=>v.trim()):x.answers.every(v=>v.trim())&&new Set(x.answers.map(v=>v.trim().toLowerCase())).size===3)
}
function compatible(c:Guide){
 const str=(v:string,n:number)=>typeof v==="string"&&v.length<=n
 const criterion=(v:string)=>str(v,110)&&/^[1-9]\d?\.[1-9]\d? /.test(v)
 return c&&typeof c.subject==="string"&&Object.hasOwn(subjects,c.subject)&&str(c.title,160)&&str(c.text,12000)&&Number.isFinite(c.minutes)&&["modern","classic"].includes(c.visual)&&
  [0,1,2].includes(c.step)&&Number.isInteger(c.pos)&&Array.isArray(c.items)&&c.items.length<=100&&!!c.items[c.pos]&&
  c.items.every(x=>x&&str(x.prompt,4000)&&str(x.skill,160)&&str(x.knowledge,300)&&str(x.process,300)&&["single_choice","open_text"].includes(x.kind)&&[0,1,2].includes(x.correct)&&
   (x.criterion===""||criterion(x.criterion))&&Array.isArray(x.extra)&&x.extra.length<20&&x.extra.every(criterion)&&
   [x.answers,x.levels].every(a=>Array.isArray(a)&&a.length===3&&a.every(v=>str(v,1000))))
}
function build(item:Item,index:number){
 const criterion=item.criterion.split(" ")[0]
 const competency="CE"+criterion.split(".")[0]
 const mapped=[item.criterion,...item.extra.filter(x=>x!==item.criterion)].map(x=>x.split(" ")[0])
 const manual=item.kind==="open_text"
 const title="Actividad "+(index+1)+" · "+item.prompt.trim().slice(0,90)
 const question={title,prompt:item.prompt.trim(),type:item.kind,points:manual?2:1,criterion,competency,
   curriculum:{profile:"2.º ESO · Andalucía",specific_competencies:Array.from(new Set(mapped.map(x=>"CE"+x.split(".")[0]))),assessment_criteria:mapped,basic_knowledge:item.knowledge.trim()?[item.knowledge.trim()]:[],cognitive_processes:item.process?[item.process]:[],skill:item.skill.trim(),
     mapping_basis:"teacher_estimate",reference:"Orden de 30 de mayo de 2023, anexo II. Selección docente."},
   ...(!manual?{options:item.answers.map(x=>x.trim()),correct_index:item.correct}:{})}
 const rubric={title,competency,criteria:[{title:item.criterion,levels:item.levels.map((descriptor,points)=>({points,descriptor,label:["Inicial","Parcial","Completa"][points]}))}]}
 return {entry:{question,...(manual?{rubric_key:"r"+index}:{})},rubric}
}
export default function GuidedExam({open,full}:{open:()=>void;full:()=>void}){
 const [subject,setSubject]=useState<Subject>("MAT"),[title,setTitle]=useState(""),[text,setText]=useState("")
 const [minutes,time]=useState(30),[visual,design]=useState("modern")
 const [items,setItems]=useState<Item[]>([fresh()]),[pos,select]=useState(0)
 const [step,go]=useState(0),[busy,lock]=useState(false),[message,notify]=useState(""),[done,finish]=useState(false)
 const [loaded,enable]=useState(false),[sync,status]=useState("Recuperando trabajo…")
 const [custom,setCustom]=useState("")
 const [removed,remember]=useState<{item:Item;pos:number}|null>(null)
 const attempt=useRef("")
 const rev=useRef(0),last=useRef(""),chain=useRef(Promise.resolve()),conflict=useRef(false)
 const [parts,setParts]=useState<Guide[]>([]),[active,setActive]=useState(0)
 const [pairSubject,pickSubject]=useState<Subject>("MAT")
 const [language,setLanguage]=useState<"ENG"|"FRA">("ENG"),[blank,setBlank]=useState(false)
 const current={subject,title,text,minutes,visual,items,pos,step}
 const all=parts.map((p,i)=>i===active?current:p)
 const multi=parts.length>0
 const snapshot=JSON.stringify(multi?{...current,parts:all,activePart:active}:current)
 function restore(c:Bundle,fromFile=false){
  if(!validBundle(c))throw Error("La copia no tiene un formato compatible.")
  setParts(c.parts??[]);setActive(c.activePart??0)
  loadPart(c,fromFile)
 }
 function loadPart(c:Guide,fromFile=false){
  setSubject(c.subject);setTitle(c.title);setText(c.text);time(c.minutes);design(c.visual);setItems(c.items);select(c.pos)
  go(fromFile?0:c.step);remember(null);setCustom("");attempt.current=""
 }
 async function upload(file?:File){
  if(!file)return
  try{
   if(file.size>512*1024)throw Error("La guía supera 512 KiB.")
   const copy=JSON.parse(await file.text())
   if(!validBundle(copy))throw Error("La copia no tiene un formato compatible.")
   if(!window.confirm("¿Cargar esta copia en la guía? Sustituirá el trabajo en curso al autoguardarse. Los exámenes ya creados se conservan."))return
   restore(copy,true);notify("Copia cargada. Revisa las actividades antes de guardarlas en el banco.")
  }catch{notify("No se pudo cargar la copia. Selecciona una guía JSON válida de hasta 512 KiB.")}
 }
 useEffect(()=>{
  let alive=true
  request("workspace/guide").then(r=>{
   if(!alive)return
   const c=r.content;rev.current=r.revision
   if(c.items){
    restore(c)
    last.current=JSON.stringify({subject:c.subject,title:c.title,text:c.text,minutes:c.minutes,visual:c.visual,items:c.items,pos:c.pos,step:c.step,...(c.parts?{parts:c.parts,activePart:c.activePart}:{})})
   }else last.current=snapshot
   status(c.items?"Trabajo recuperado":Number.isInteger(c.lastDraftId)?"Último borrador creado · "+c.lastDraftId+" · Disponible en el constructor":"Autoguardado disponible");enable(true)
  }).catch(e=>status(e.message))
  return ()=>{alive=false}
 },[])
 function persist(value:string){
  if(conflict.current||last.current===value)return chain.current
  last.current=value;status("Guardando…")
  chain.current=chain.current.then(async()=>{
   if(conflict.current)return
   try{
    const r=await request("workspace/guide",{revision:rev.current,content:JSON.parse(value)},"PUT")
    rev.current=r.revision
    if(last.current===value)status(value==="{}"?"Trabajo finalizado":"Guardado en el servidor")
   }catch(e){conflict.current=true;status("Cambios sin guardar. "+(e as Error).message)}
  })
  return chain.current
 }
 useEffect(()=>{
  if(!loaded||done)return
  if(last.current!==snapshot&&!conflict.current)status("Cambios pendientes")
  const timer=setTimeout(()=>void persist(snapshot),650)
  return ()=>clearTimeout(timer)
 },[loaded,snapshot,done])
 const pending=useRef<()=>void>(()=>{})
 pending.current=()=>{if(loaded&&!done)void persist(snapshot)}
 useEffect(()=>()=>pending.current(),[])
 useEffect(()=>{
  if(!busy&&!sync.startsWith("Cambios")&&!sync.startsWith("Guardando"))return
  const warn=(e:BeforeUnloadEvent)=>{e.preventDefault();e.returnValue=""}
  window.addEventListener("beforeunload",warn);return ()=>window.removeEventListener("beforeunload",warn)
 },[sync,busy])
 async function retry(){
  if(busy)return
  lock(true)
  try{
   const current=await request("workspace/guide")
   if(current.revision!==rev.current){
    status("Cambios sin guardar. Hay otra versión en el servidor. Copia tu trabajo antes de recargar.")
    return
   }
   conflict.current=false;last.current=""
   await persist(snapshot)
  }catch{status("Cambios sin guardar. No hay conexión con el servidor.")}
  finally{lock(false)}
 }
 function download(){
  const url=URL.createObjectURL(new Blob([snapshot],{type:"application/json"}))
  const link=document.createElement("a")
  link.href=url;link.download="guia-docente-privada.json";link.click()
  setTimeout(()=>URL.revokeObjectURL(url),1000)
 }
 const item=items[pos],manual=item.kind==="open_text"
 const patch=(v:Partial<Item>)=>setItems(items.map((x,i)=>i===pos?{...x,...v}:x))
 const ready=complete(item)
 const incomplete=items.findIndex(x=>!complete(x))
 const choices=[...new Set([...subjects[subject],...items.flatMap(i=>[i.criterion,...i.extra]).filter(Boolean)])]
 function start(codes:Subject[],empty=false){
  if((title||text||multi||removed||JSON.stringify(items)!==JSON.stringify([fresh()]))&&!window.confirm("¿Sustituir el trabajo de la guía? Descarga antes una copia si deseas conservarlo. Los borradores del constructor no cambian."))return
  const next=codes.flatMap(code=>[sample(code,0,visual,empty),sample(code,1,visual,empty)])
  setParts(next);setActive(0);loadPart(next[0]);notify("")
 }
 function switchPart(i:number){
  if(i===active)return
  setParts(all);setActive(i);loadPart(all[i]);notify("")
 }
 function pack(g:Guide,index:number){
  const data=g.items.map(build)
  const name=multi?names[g.subject]+" · Parte "+(index%2+1)+" · "+g.title.trim():g.title.trim()
  return {schema_version:1,grade_code:"eso_2",visual_template:g.visual,title:name.slice(0,160),
   code:g.subject+"-"+attempt.current+"-"+(index+1),duration_minutes:g.minutes,mode:multi?"faithful":"training",
   package:{schema_version:2,subject_code:g.subject,rights_confirmed:true,stimuli:{base:{title:g.title.trim(),text:g.text.trim()}},
    questions:data.map(x=>({...x.entry,stimulus_key:"base"})),
    rubrics:Object.fromEntries(data.flatMap((x,i)=>x.entry.rubric_key?[["r"+i,x.rubric]]:[]))},
   units:[{title:g.title.trim(),stimulus_key:"base",question_positions:g.items.map((_,i)=>i)}]}
 }
 async function save(){
  if(busy||done||multi&&!all.every(readyPart))return
  if(incomplete>=0){select(incomplete);go(1);notify("Completa esta actividad antes de guardar.");return}
  lock(true);notify("Guardando…")
  try{
   await persist(snapshot)
   if(conflict.current)throw Error("No se pudo sincronizar la guía. Conserva los cambios antes de recargar.")
   if(!attempt.current)attempt.current=String(Date.now())
   const body=multi?{parts:all.map(pack)}:pack(current,0)
   const response=await fetch("/api/teacher/workspace/guide/"+rev.current+(multi?"/finish-parts":"/finish"),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)})
   const result=await response.json()
   if(!response.ok)throw Error(typeof result.detail==="string"?result.detail:"Revisa los datos y la materia activa.")
   status("Trabajo finalizado");finish(true);notify(multi?result.ids.length+" borradores de 30 minutos guardados. Revisa y publica cada parte antes de programar la serie.":"Borrador "+result.id+" creado. Las actividades y rúbricas están en el banco. En el constructor pulsa Mis borradores.")
  }catch(e){notify(e instanceof TypeError||e instanceof SyntaxError?"Sin confirmación del servidor. Vuelve a pulsar Guardar para comprobar el resultado sin duplicar la prueba.":(e as Error).message)}
  finally{lock(false)}
 }
 return <div className="guided"><h2>Creación guiada · 2.º ESO</h2>
 <div className="full-link"><div><strong>Simulacro completo</strong><p>Dos partes de 10 preguntas por materia · 30 minutos cada una</p></div>
 <button type="button" className="primary-plan" disabled={!loaded||busy||sync.startsWith("Cambios")||sync.startsWith("Guardando")} onClick={full}>Preparar desde los modelos</button></div>
 <details className="guide-support"><summary>Adaptaciones y ampliaciones de tiempo</summary>
 <p>La duración base se mantiene para el grupo. En Convocatorias → Preparación, selecciona las plazas antes del reparto y asigna los minutos autorizados para cada parte. No introduzcas diagnósticos.</p>
 <p>El alumnado puede ajustar el tamaño del texto, el contraste y la disposición en una columna. Durante una sesión activa, usa Supervisión para ampliar el tiempo individual.</p></details>
 <p role="status">{sync}</p>
 {conflict.current&&<aside role="alert"><p>Conserva una copia privada antes de salir. El archivo incluye las soluciones.</p>
 <button type="button" disabled={busy} onClick={()=>void retry()}>Reintentar guardado</button>
 <button type="button" onClick={download}>Descargar copia de la guía</button></aside>}
 {loaded&&!done&&!conflict.current&&<details><summary>Copia privada de la guía</summary>
 <p>Incluye las soluciones y las rúbricas. Guárdala en un lugar privado.</p>
 <button type="button" disabled={busy} onClick={download}>Descargar copia de la guía</button>
 <label>Recuperar copia JSON<input type="file" accept=".json" disabled={busy} onChange={e=>{void upload(e.target.files?.[0]);e.target.value=""}}/></label></details>}
 {!loaded?null:done?<button onClick={open}>Ir al constructor</button>:<form onSubmit={e=>{e.preventDefault();if(step===0)go(1);else if(step===1&&ready){if(incomplete<0)go(2);else select(incomplete)}else if(step===2)void save()}}>
 <strong>Paso {step+1} de 3 · {["Preparar","Crear actividades","Revisar"][step]}</strong>
 {!multi&&step===0&&<div className="guide-start">
 <h3>Ejemplos breves por materia</h3>
 <div className="guide-options">{(Object.keys(names) as Subject[]).map(code=>
  <button type="button" key={code} onClick={()=>{
   if((title||text||removed||JSON.stringify(items)!==JSON.stringify([fresh()]))&&!window.confirm("¿Sustituir el contenido actual de la guía por el ejemplo?"))return
   loadPart({...sample(code,0,visual),step:1});notify("")
  }}><strong>{names[code]}</strong><small>{examples[code][0][0]}</small></button>)}</div>
 <p>Cada ejemplo incluye dos actividades, una automática y otra con rúbrica. Amplía el contenido antes de usarlo con el grupo.</p>
 <h3>Crear mis propias sesiones de 30 minutos</h3>
 <div className="guide-grid">
 <label>Materia para dos partes<select value={pairSubject} onChange={e=>pickSubject(e.target.value as Subject)}>{(Object.keys(names) as Subject[]).map(s=><option key={s} value={s}>{names[s]}</option>)}</select></label>
 <label>Idioma para la serie completa<select value={language} onChange={e=>setLanguage(e.target.value as "ENG"|"FRA")}><option value="ENG">Inglés</option><option value="FRA">Francés</option></select></label>
 <label>Contenido inicial<select value={blank?"blank":"sample"} onChange={e=>setBlank(e.target.value==="blank")}><option value="sample">Ejemplos editables</option><option value="blank">En blanco</option></select></label></div>
 <button type="button" onClick={()=>start([pairSubject],blank)}>Preparar {names[pairSubject]} · 2 × 30 min</button>
 <button type="button" onClick={()=>start(["LEN","MAT",language],blank)}>Preparar serie · 6 × 30 min</button>
 <h3>O crear una prueba independiente</h3>
 </div>}
 {multi&&<fieldset className="part-plan" disabled={busy}><legend>{all.length} sesiones · 30 min por parte</legend>
 <div className="part-buttons">{all.map((p,i)=><button type="button" key={i} aria-current={active===i?"step":undefined} onClick={()=>switchPart(i)}>
 <strong>{names[p.subject]} · Parte {i%2+1}</strong><small>{p.items.length} actividades · {readyPart(p)?"Completa":"Pendiente"}</small></button>)}</div>
 <p>Cada parte tiene su propio reloj. Revisa el contenido y la duración antes de guardar. Los ejemplos son breves.</p>
 <button type="button" onClick={()=>{if(window.confirm("¿Conservar solo la parte actual en la guía? Las demás partes sin guardar se perderán.")){setParts([]);setActive(0);go(0)}}}>Conservar solo esta parte</button></fieldset>}
 {step===0?<><div className="guide-grid">
 <label>Materia<select disabled={multi||!!removed||items.some(x=>x.criterion!==""||x.extra.length>0)} value={subject} onChange={e=>{setSubject(e.target.value as Subject);pickSubject(e.target.value as Subject);setCustom("")}}>{Object.keys(subjects).map((s,i)=><option key={s} value={s}>{["Matemáticas","Lengua","Inglés","Francés"][i]}</option>)}</select></label>
 <label>Minutos<input disabled={multi} required type="number" min={5} max={240} value={minutes||""} onChange={e=>time(Number(e.target.value))}/></label>
 <label>Diseño del alumnado<select value={visual} onChange={e=>design(e.target.value)}><option value="modern">Moderno</option><option value="classic">Clásico · tipo Junta</option></select></label></div>
 <label>Título del examen<input required maxLength={160} value={title} onChange={e=>setTitle(e.target.value)}/></label>
 <label>Texto o situación de partida<textarea required maxLength={12000} value={text} onChange={e=>setText(e.target.value)}/></label>
 <button type="submit" disabled={!title.trim()||!text.trim()}>Crear actividades</button></>:step===1?<><h3>{names[subject]} · {title}</h3><p className="guide-stimulus">{text}</p><h3>Actividad {pos+1} de {items.length}</h3>
 {items.length>1&&<label>Ir a la actividad<select value={pos} onChange={e=>{select(Number(e.target.value));setCustom("")}}>{items.map((x,i)=><option key={i} value={i}>{i+1} · {complete(x)?"Lista":"Pendiente"} · {x.prompt.slice(0,55)}</option>)}</select></label>}
 <label>Enunciado<textarea maxLength={4000} value={item.prompt} onChange={e=>patch({prompt:e.target.value})}/></label>
 <div className="guide-grid"><label>Corrección<select value={item.kind} onChange={e=>patch({kind:e.target.value})}><option value="single_choice">Automática · elección única</option><option value="open_text">Docente · respuesta abierta</option></select></label>
 <label>Criterio y competencia<select value={item.criterion} onChange={e=>patch({criterion:e.target.value,extra:item.extra.filter(x=>x!==e.target.value)})}><option value="">Elige un criterio</option>{choices.map(x=><option key={x} value={x}>CE{x.split(".")[0]} · {x}</option>)}</select></label>
 <label>Destreza observable<input maxLength={160} value={item.skill} placeholder="Ej. Interpretar una gráfica" onChange={e=>patch({skill:e.target.value})}/></label></div>
 <details><summary>Más criterios, saberes y procesos</summary>
 {choices.filter(x=>x!==item.criterion).map(x=><label key={x}><input type="checkbox" disabled={item.extra.length>=19&&!item.extra.includes(x)} checked={item.extra.includes(x)} onChange={e=>patch({extra:e.target.checked?[...item.extra,x]:item.extra.filter(y=>y!==x)})}/> CE{x.split(".")[0]} · {x}</label>)}
 <label>Otro criterio del anexo II<input value={custom} maxLength={100} placeholder="Código y descripción, p. ej. 1.1 Interpretar problemas" onChange={e=>setCustom(e.target.value)}/></label>
 <button type="button" disabled={!/^[1-9]\d?\.[1-9]\d?\s+\S/.test(custom.trim())} onClick={()=>{
  const code=custom.trim().split(/\s/)[0],entry=choices.find(x=>x.split(" ")[0]===code)??custom.trim().replace(/\s+/," · ")
  if(!item.criterion)patch({criterion:entry})
  else if(item.extra.length<19&&item.criterion!==entry&&!item.extra.includes(entry))patch({extra:[...item.extra,entry]})
  setCustom("")
 }}>Vincular criterio docente</button>
 <small>El número anterior al punto identifica la competencia específica. Verifica el código y el curso en el BOJA. La aplicación no comprueba los códigos añadidos a mano.</small>
 <label>Saber básico o referencia curricular<input maxLength={300} value={item.knowledge} onChange={e=>patch({knowledge:e.target.value})}/></label>
 <label>Proceso principal<select value={item.process} onChange={e=>patch({process:e.target.value})}><option value="">Sin especificar</option>{["Localizar información","Interpretar","Aplicar","Razonar y justificar","Valorar","Redactar"].map(x=><option key={x}>{x}</option>)}</select></label>
 <a href="https://www.juntadeandalucia.es/boja/2023/104/36" target="_blank" rel="noreferrer">Consultar la Orden de ESO en el BOJA</a>
 </details>
 <small>Selección orientativa del anexo II de la Orden de 30 de mayo de 2023. Revisa la correspondencia en el banco antes de publicar.</small>
 {manual?<><h3>Rúbrica · {item.criterion}</h3><p>Describe qué debe demostrar la respuesta en cada nivel. Ollama puede sugerir un nivel si está habilitado. Tú decides la puntuación.</p>
 {item.levels.map((v,i)=><label key={i}>{["0 · Inicial","1 · Parcial","2 · Completa"][i]}<input maxLength={1000} value={v} onChange={e=>patch({levels:item.levels.map((x,j)=>i===j?e.target.value:x)})}/></label>)}</>:<>
 {item.answers.map((v,i)=><label key={i}>Opción {i+1}<input maxLength={1000} value={v} onChange={e=>patch({answers:item.answers.map((x,j)=>i===j?e.target.value:x)})}/></label>)}
 <label>Respuesta correcta · 1 punto<select value={item.correct} onChange={e=>patch({correct:Number(e.target.value)})}>{item.answers.map((x,i)=><option key={i} value={i}>{i+1} · {x}</option>)}</select></label></>}
 <button type="button" onClick={()=>go(0)}>Datos generales</button>
 <button type="button" disabled={!ready||items.length>=100} onClick={()=>{select(items.length);setItems([...items,fresh()])}}>Añadir otra</button>
 {items.length>1&&<button type="button" onClick={()=>{remember({item,pos});setItems(items.filter((_,i)=>i!==pos));select(0)}}>Quitar esta actividad</button>}
 {removed&&items.length<100&&<button type="button" onClick={()=>{const restored=[...items];restored.splice(removed.pos,0,removed.item);setItems(restored);select(removed.pos);remember(null)}}>Deshacer eliminación</button>}
 <button type="submit" disabled={!ready}>{ready&&incomplete>=0?"Completar actividad "+(incomplete+1):"Revisar examen"}</button></>:<fieldset disabled={busy}>
 <legend>{title} · {minutes} min · {items.reduce((a,x)=>a+(x.kind==="open_text"?2:1),0)} puntos</legend><p>{text}</p>
 {items.map((x,i)=><article key={i}><strong>{i+1}. {x.prompt}</strong><p>{x.criterion} · {x.skill}</p>
 <p>{x.kind==="open_text"?"Rúbrica · "+x.levels.join(" / "):"Solución · "+x.answers[x.correct]}</p>
 <button type="button" onClick={()=>{select(i);go(1)}}>Editar actividad {i+1}</button></article>)}
 {multi&&<><h3>Resumen de la serie</h3>{all.map((p,i)=><p key={i}>{names[p.subject]} · Parte {i%2+1} · {p.title} · {p.items.length} actividades · {readyPart(p)?"Completa":"Pendiente"}</p>)}</>}
 <label><input key={active} type="checkbox" required/> Confirmo que puedo utilizar estos materiales y que no contienen datos personales.</label>
 {multi&&!all.every(readyPart)&&<p role="status">Abre las partes pendientes y completa sus datos y actividades antes de guardar.</p>}
 <button type="submit" disabled={multi&&!all.every(readyPart)}>{multi?"Guardar las "+all.length+" partes":"Guardar examen y actividades"}</button></fieldset>}
 </form>}<p role="status">{message}</p></div>
}
