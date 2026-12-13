import {useState} from "react"

const foreign=["1.1 · Comprender textos","2.2 · Redactar textos"]
const subjects={
 MAT:["1.1 · Interpretar problemas","1.3 · Obtener soluciones","2.1 · Comprobar soluciones","8.1 · Comunicar razonamientos"],
 LEN:["2.1 · Comprensión oral","4.1 · Comprensión escrita","5.1 · Planificar y redactar"],
 ENG:foreign,FRA:foreign
}
type Subject=keyof typeof subjects
const fresh=()=>({prompt:"",kind:"single_choice",answers:["","",""],correct:0,criterion:"",skill:"",levels:["No hay evidencia pertinente.","",""]})
type Item=ReturnType<typeof fresh>
function build(item:Item,index:number){
 const criterion=item.criterion.split(" ")[0]
 const competency="CE"+criterion.split(".")[0]
 const manual=item.kind==="open_text"
 const title="Actividad "+(index+1)+" · "+item.prompt.trim().slice(0,90)
 const question={title,prompt:item.prompt.trim(),type:item.kind,points:manual?2:1,criterion,competency,
   curriculum:{profile:"2.º ESO · Andalucía",specific_competencies:[competency],assessment_criteria:[criterion],skill:item.skill.trim(),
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
 const item=items[pos],manual=item.kind==="open_text"
 const patch=(v:Partial<Item>)=>setItems(items.map((x,i)=>i===pos?{...x,...v}:x))
 const ready=!!item.prompt.trim()&&!!item.criterion&&!!item.skill.trim()&&(manual?item.levels.every(x=>x.trim()):item.answers.every(x=>x.trim())&&new Set(item.answers.map(x=>x.trim().toLowerCase())).size===3)
 async function save(){
  if(busy||done)return
  lock(true);notify("Guardando…")
  try{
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
   finish(true);notify("Borrador "+result.id+" creado. Las actividades y rúbricas están en el banco. En el constructor pulsa Mis borradores.")
  }catch(e){notify(e instanceof Error?e.message:"Comprueba Mis borradores antes de repetir.")}
  finally{lock(false)}
 }
 return <div className="guided"><h2>Creación guiada · 2.º ESO</h2>
 <p>Una actividad o un examen con un estímulo común. Para varias unidades o audios, continúa en el constructor.</p>
 {done?<button onClick={open}>Ir al constructor</button>:<form onSubmit={e=>{e.preventDefault();if(step===0)go(1);else if(step===1&&ready)go(2);else if(step===2)void save()}}>
 <strong>Paso {step+1} de 3 · {["Preparar","Crear actividades","Revisar"][step]}</strong>
 {step===0?<><div className="guide-grid">
 <label>Materia<select disabled={items.some(x=>x.criterion!=="")} value={subject} onChange={e=>setSubject(e.target.value as Subject)}>{Object.keys(subjects).map((s,i)=><option key={s} value={s}>{["Matemáticas","Lengua","Inglés","Francés"][i]}</option>)}</select></label>
 <label>Minutos<input required type="number" min={5} max={240} value={minutes||""} onChange={e=>time(Number(e.target.value))}/></label>
 <label>Diseño del alumnado<select value={visual} onChange={e=>design(e.target.value)}><option value="modern">Moderno</option><option value="classic">Clásico · tipo Junta</option></select></label></div>
 <label>Título del examen<input required maxLength={160} value={title} onChange={e=>setTitle(e.target.value)}/></label>
 <label>Texto o situación de partida<textarea required maxLength={12000} value={text} onChange={e=>setText(e.target.value)}/></label>
 <button type="submit" disabled={!title.trim()||!text.trim()}>Crear actividades</button></>:step===1?<><h3>Actividad {pos+1} de {items.length}</h3>
 <label>Enunciado<textarea maxLength={4000} value={item.prompt} onChange={e=>patch({prompt:e.target.value})}/></label>
 <div className="guide-grid"><label>Corrección<select value={item.kind} onChange={e=>patch({kind:e.target.value})}><option value="single_choice">Automática · elección única</option><option value="open_text">Docente · respuesta abierta</option></select></label>
 <label>Criterio y competencia<select value={item.criterion} onChange={e=>patch({criterion:e.target.value})}><option value="">Elige un criterio</option>{subjects[subject].map(x=><option key={x} value={x}>CE{x[0]} · {x}</option>)}</select></label>
 <label>Destreza observable<input maxLength={160} value={item.skill} placeholder="Ej. Interpretar una gráfica" onChange={e=>patch({skill:e.target.value})}/></label></div>
 <small>Selección orientativa del anexo II de la Orden de 30 de mayo de 2023. Revisa la correspondencia en el banco antes de publicar.</small>
 {manual?<><h3>Rúbrica · {item.criterion}</h3><p>Describe qué debe demostrar la respuesta en cada nivel. Ollama puede sugerir un nivel si está habilitado. Tú decides la puntuación.</p>
 {item.levels.map((v,i)=><label key={i}>{["0 · Inicial","1 · Parcial","2 · Completa"][i]}<input maxLength={1000} value={v} onChange={e=>patch({levels:item.levels.map((x,j)=>i===j?e.target.value:x)})}/></label>)}</>:<>
 {item.answers.map((v,i)=><label key={i}>Opción {i+1}<input maxLength={1000} value={v} onChange={e=>patch({answers:item.answers.map((x,j)=>i===j?e.target.value:x)})}/></label>)}
 <label>Respuesta correcta · 1 punto<select value={item.correct} onChange={e=>patch({correct:Number(e.target.value)})}>{item.answers.map((x,i)=><option key={i} value={i}>{i+1} · {x}</option>)}</select></label></>}
 <button type="button" onClick={()=>go(0)}>Datos generales</button>
 <button type="button" disabled={!ready||items.length>=100} onClick={()=>{select(items.length);setItems([...items,fresh()])}}>Añadir otra</button>
 {items.length>1&&<button type="button" onClick={()=>{setItems(items.filter((_,i)=>i!==pos));select(0)}}>Quitar esta actividad</button>}
 <button type="submit" disabled={!ready}>Revisar examen</button></>:<fieldset disabled={busy}>
 <legend>{title} · {minutes} min · {items.reduce((a,x)=>a+(x.kind==="open_text"?2:1),0)} puntos</legend><p>{text}</p>
 {items.map((x,i)=><article key={i}><strong>{i+1}. {x.prompt}</strong><p>{x.criterion} · {x.skill}</p>
 <p>{x.kind==="open_text"?"Rúbrica · "+x.levels.join(" / "):"Solución · "+x.answers[x.correct]}</p>
 <button type="button" onClick={()=>{select(i);go(1)}}>Editar actividad {i+1}</button></article>)}
 <label><input type="checkbox" required/> Confirmo que puedo utilizar estos materiales y que no contienen datos personales.</label>
 <button type="submit">Guardar examen y actividades</button></fieldset>}
 </form>}<p role="status">{message}</p></div>
}
