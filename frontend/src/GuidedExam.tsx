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
export default function GuidedExam({open}:{open:()=>void}){
 const [subject,setSubject]=useState<Subject>("MAT"),[title,setTitle]=useState(""),[text,setText]=useState("")
 const [minutes,time]=useState(60),[visual,design]=useState("modern")
 const [items,setItems]=useState<Item[]>([fresh()]),[pos,select]=useState(0)
 const [step,go]=useState(0),[busy,lock]=useState(false),[message,notify]=useState(""),[done,finish]=useState(false)
 const [loaded,enable]=useState(false),[sync,status]=useState("Recuperando trabajo…")
 const [custom,setCustom]=useState("")
 const [removed,remember]=useState<{item:Item;pos:number}|null>(null)
 const rev=useRef(0),last=useRef(""),chain=useRef(Promise.resolve()),conflict=useRef(false)
 const snapshot=JSON.stringify({subject,title,text,minutes,visual,items,pos,step})
 useEffect(()=>{
  let alive=true
  request("workspace/guide").then(r=>{
   if(!alive)return
   const c=r.content;rev.current=r.revision
   if(c.items){
    if(typeof c.title!=="string"||typeof c.text!=="string"||!Number.isInteger(c.pos)||![0,1,2].includes(c.step)||!Array.isArray(c.items)||!c.items[c.pos]||!Object.hasOwn(subjects,c.subject)||!c.items.every((i:Item)=>[i.prompt,i.criterion,i.skill,i.process,i.knowledge].every(v=>typeof v==="string")&&[i.answers,i.levels,i.extra].every(a=>Array.isArray(a)&&a.every(v=>typeof v==="string"))&&i.answers.length===3&&i.levels.length===3))throw Error("La copia no tiene un formato compatible.")
    setSubject(c.subject);setTitle(c.title);setText(c.text);time(c.minutes);design(c.visual);setItems(c.items);select(c.pos);go(c.step)
    last.current=JSON.stringify({subject:c.subject,title:c.title,text:c.text,minutes:c.minutes,visual:c.visual,items:c.items,pos:c.pos,step:c.step})
   }else last.current=snapshot
   status(c.items?"Trabajo recuperado":"Autoguardado disponible");enable(true)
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
 const item=items[pos],manual=item.kind==="open_text"
 const patch=(v:Partial<Item>)=>setItems(items.map((x,i)=>i===pos?{...x,...v}:x))
 const ready=!!item.prompt.trim()&&!!item.criterion&&!!item.skill.trim()&&(manual?item.levels.every(x=>x.trim()):item.answers.every(x=>x.trim())&&new Set(item.answers.map(x=>x.trim().toLowerCase())).size===3)
 const choices=[...new Set([...subjects[subject],...items.flatMap(i=>[i.criterion,...i.extra]).filter(Boolean)])]
 function example(){
  setSubject("MAT");setTitle("Una visita al museo");time(15)
  setText("Una clase de 24 estudiantes visita un museo. Cada entrada cuesta 3 €. El grupo dispone de 80 € para las entradas.")
  setItems([
   {...fresh(),prompt:"¿Cuánto cuestan todas las entradas?",answers:["27 €","72 €","80 €"],correct:1,criterion:subjects.MAT[1],skill:"Calcular el coste total",process:"Aplicar"},
   {...fresh(),kind:"open_text",prompt:"¿Basta el presupuesto? Justifica tu respuesta y calcula cuánto sobra o falta.",criterion:subjects.MAT[3],skill:"Explicar un cálculo y su conclusión",process:"Razonar y justificar",levels:["No responde o el razonamiento es incorrecto.","Indica que alcanza y aporta un cálculo correcto, pero la justificación es incompleta.","Explica que 24 × 3 son 72 € y que al restarlos de 80 € sobran 8 €."]}
  ])
  select(0);go(1)
 }
 async function save(){
  if(busy||done)return
  lock(true);notify("Guardando…")
  try{
   await persist(snapshot)
   if(conflict.current)throw Error("No se pudo sincronizar la guía. Conserva los cambios antes de recargar.")
   const data=items.map(build)
   const payload={schema_version:1,grade_code:"eso_2",visual_template:visual,title:title.trim(),code:subject+"-"+Date.now(),duration_minutes:minutes,mode:"training",
    package:{schema_version:2,subject_code:subject,rights_confirmed:true,questions:data.map(x=>x.entry),
     rubrics:Object.fromEntries(data.flatMap((x,i)=>x.entry.rubric_key?[["r"+i,x.rubric]]:[]))},
    units:[{title:title.trim(),question_positions:items.map((_,i)=>i)}]}
   const response=await fetch("/api/teacher/exam-drafts/import-package",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({...payload,
    package:{...payload.package,stimuli:{base:{title:title.trim(),text:text.trim()}},questions:data.map(x=>({...x.entry,stimulus_key:"base"}))},
    units:[{...payload.units[0],stimulus_key:"base"}]})})
   const result=await response.json()
   if(!response.ok)throw Error(typeof result.detail==="string"?result.detail:"Revisa los datos y la materia activa.")
   await persist("{}");finish(true);notify("Borrador "+result.id+" creado. Las actividades y rúbricas están en el banco. En el constructor pulsa Mis borradores.")
  }catch(e){notify(e instanceof Error?e.message:"Comprueba Mis borradores antes de repetir.")}
  finally{lock(false)}
 }
 return <div className="guided"><h2>Creación guiada · 2.º ESO</h2>
 <p>Una actividad o un examen con un estímulo común. Para varias unidades o audios, continúa en el constructor.</p>
 <p role="status">{sync}</p>
 {!loaded?null:done?<button onClick={open}>Ir al constructor</button>:<form onSubmit={e=>{e.preventDefault();if(step===0)go(1);else if(step===1&&ready)go(2);else if(step===2)void save()}}>
 <strong>Paso {step+1} de 3 · {["Preparar","Crear actividades","Revisar"][step]}</strong>
 {step===0?<>{!title&&!text&&items.length===1&&!removed&&Object.entries(fresh()).every(([k,v])=>JSON.stringify(item[k as keyof Item])===JSON.stringify(v))&&<p><button type="button" onClick={example}>Probar con un ejemplo de Matemáticas</button> Incluye una pregunta automática y una rúbrica. Se guarda en tu espacio hasta que decidas incorporarlo al banco.</p>}<div className="guide-grid">
 <label>Materia<select disabled={!!removed||items.some(x=>x.criterion!==""||x.extra.length>0)} value={subject} onChange={e=>{setSubject(e.target.value as Subject);setCustom("")}}>{Object.keys(subjects).map((s,i)=><option key={s} value={s}>{["Matemáticas","Lengua","Inglés","Francés"][i]}</option>)}</select></label>
 <label>Minutos<input required type="number" min={5} max={240} value={minutes||""} onChange={e=>time(Number(e.target.value))}/></label>
 <label>Diseño del alumnado<select value={visual} onChange={e=>design(e.target.value)}><option value="modern">Moderno</option><option value="classic">Clásico · tipo Junta</option></select></label></div>
 <label>Título del examen<input required maxLength={160} value={title} onChange={e=>setTitle(e.target.value)}/></label>
 <label>Texto o situación de partida<textarea required maxLength={12000} value={text} onChange={e=>setText(e.target.value)}/></label>
 <button type="submit" disabled={!title.trim()||!text.trim()}>Crear actividades</button></>:step===1?<><h3>Actividad {pos+1} de {items.length}</h3>
 <label>Enunciado<textarea maxLength={4000} value={item.prompt} onChange={e=>patch({prompt:e.target.value})}/></label>
 <div className="guide-grid"><label>Corrección<select value={item.kind} onChange={e=>patch({kind:e.target.value})}><option value="single_choice">Automática · elección única</option><option value="open_text">Docente · respuesta abierta</option></select></label>
 <label>Criterio y competencia<select value={item.criterion} onChange={e=>patch({criterion:e.target.value,extra:item.extra.filter(x=>x!==e.target.value)})}><option value="">Elige un criterio</option>{choices.map(x=><option key={x} value={x}>CE{x.split(".")[0]} · {x}</option>)}</select></label>
 <label>Destreza observable<input maxLength={160} value={item.skill} placeholder="Ej. Interpretar una gráfica" onChange={e=>patch({skill:e.target.value})}/></label></div>
 <details><summary>Más criterios, saberes y procesos</summary>
 {choices.filter(x=>x!==item.criterion).map(x=><label key={x}><input type="checkbox" checked={item.extra.includes(x)} onChange={e=>patch({extra:e.target.checked?[...item.extra,x]:item.extra.filter(y=>y!==x)})}/> CE{x.split(".")[0]} · {x}</label>)}
 <label>Otro criterio del anexo II<input value={custom} maxLength={100} placeholder="Código y descripción, p. ej. 1.1 Interpretar problemas" onChange={e=>setCustom(e.target.value)}/></label>
 <button type="button" disabled={!/^[1-9]\d?\.[1-9]\d?\s+\S/.test(custom.trim())} onClick={()=>{
  const code=custom.trim().split(/\s/)[0],entry=choices.find(x=>x.split(" ")[0]===code)??custom.trim().replace(/\s+/," · ")
  if(!item.criterion)patch({criterion:entry})
  else if(item.criterion!==entry&&!item.extra.includes(entry))patch({extra:[...item.extra,entry]})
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
 <button type="submit" disabled={!ready}>Revisar examen</button></>:<fieldset disabled={busy}>
 <legend>{title} · {minutes} min · {items.reduce((a,x)=>a+(x.kind==="open_text"?2:1),0)} puntos</legend><p>{text}</p>
 {items.map((x,i)=><article key={i}><strong>{i+1}. {x.prompt}</strong><p>{x.criterion} · {x.skill}</p>
 <p>{x.kind==="open_text"?"Rúbrica · "+x.levels.join(" / "):"Solución · "+x.answers[x.correct]}</p>
 <button type="button" onClick={()=>{select(i);go(1)}}>Editar actividad {i+1}</button></article>)}
 <label><input type="checkbox" required/> Confirmo que puedo utilizar estos materiales y que no contienen datos personales.</label>
 <button type="submit">Guardar examen y actividades</button></fieldset>}
 </form>}<p role="status">{message}</p></div>
}
