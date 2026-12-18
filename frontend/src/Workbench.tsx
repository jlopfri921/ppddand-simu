import {matchesScope} from "./taskFilters"
import {Icon} from "./ManagementNav"
import {useEffect,useState} from "react"
import {gradeLabel} from "./educationGrades"

export async function request(path:string,body?:unknown,method=body===undefined?"GET":"POST"){
 const r=await fetch("/api/teacher/"+path,{method,headers:body===undefined?{}:{"Content-Type":"application/json"},body:JSON.stringify(body),cache:"no-store"})
 const d=await r.json()
 if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Revisa los datos y permisos ("+r.status+")")
 return d
}
type Session={academic_start_year?:number;grade_code?:string|null;id:number;title:string;status:string;created_by:number;scheduled_at:string;group_name:string}
type Draft={id:number;title:string}
export function Desk({owner,open,sessions,scope}:{sessions:(status:"draft"|"open")=>void;scope:{academicYear:string;grade:string};owner:number;open:(id:"builder"|"convocations"|"guide"|"assemble"|"plan"|"templates",draft?:number)=>void}){
 const [work,set]=useState<{sessions:Session[];drafts:Draft[];saved:boolean}|null>(null)
 const [deleted,trash]=useState<Draft[]>([]),[message,notify]=useState(""),[busy,lock]=useState(false)
 async function load(){
  const [a,b,c,d]=await Promise.all(["convocations","exam-drafts","discarded-exams","workspace/guide"].map(x=>request(x)))
  set({sessions:(a.convocations??[]).filter((x:Session)=>x.created_by===owner),drafts:b.drafts??[],saved:!!d.content?.items})
  trash(c.items??[])
 }
 async function refresh(id?:number){
  lock(true);notify("")
  try{if(id)await request("discarded-exams/"+id+"/restore",{});await load();if(id)notify("Recuperado en Mis borradores.")}
  catch(e){notify((e as Error).message)}finally{lock(false)}
 }
 useEffect(()=>{void refresh()},[owner])
 const scoped=work?.sessions.filter(c=>matchesScope(c,scope))??[]
 const next=scoped.filter(s=>s.status==="draft"&&Date.parse(s.scheduled_at)>=Date.now()).sort((a,b)=>Date.parse(a.scheduled_at)-Date.parse(b.scheduled_at))[0]
 return <div className="desk-work">
 {work&&<><div className="work-overview">
 <div className="drafts-panel">
  <div><h3>Mis borradores <small>{work.drafts.length}</small></h3><button onClick={()=>open("builder",0)}>Ver todos <Icon name="arrow"/></button></div>
  {work.drafts.slice(0,5).map(d=><button key={d.id} onClick={()=>open("builder",d.id)}><Icon name="design"/><span>{d.title}</span><Icon name="arrow"/></button>)}
  {!work.drafts.length&&<p>Empieza con la creación guiada o selecciona un modelo de ejemplo.</p>}
 </div>
 <div className="work-side">
  <h3>Mis convocatorias</h3>
  <button onClick={()=>sessions("draft")}>Por preparar <strong>{scoped.filter(s=>s.status==="draft").length}</strong></button>
  <button onClick={()=>sessions("open")}>En curso <strong>{scoped.filter(s=>s.status==="open").length}</strong></button>
  <button onClick={()=>open("convocations")}>Ver convocatorias <Icon name="arrow"/></button>
  <h3>Accesos rápidos</h3>
  <button onClick={()=>open("builder")}>Constructor de exámenes <Icon name="arrow"/></button>
  <button onClick={()=>open("templates")}>Modelos de ejemplo <Icon name="arrow"/></button>
 </div>
 </div>
 {work.saved&&<button onClick={()=>open("guide")}>Continuar creación guardada</button>}
 {next&&<p>Próxima sesión · {next.title} · {next.group_name} · {new Date(next.scheduled_at).toLocaleString("es-ES")}</p>}
 <details><summary>Cómo preparar tu primer simulacro</summary><ol>
 <li>En Creación guiada prueba el ejemplo o redacta tus actividades. Guarda el examen y revisa sus soluciones.</li>
 <li>En el banco valida preguntas, rúbricas y recursos. En el constructor abre Mis borradores y comprueba el diseño del alumnado.</li>
 <li>Revisa y publica la versión. En Programar simulacro elige los grupos del curso activo y asigna responsables.</li>
 <li>Genera las tarjetas de acceso y comprueba los tiempos. El aplicador abre el acceso cuando el aula esté preparada.</li>
 </ol></details>
 <details><summary>Papelera de borradores ({deleted.length})</summary><p>Se conservan los 30 últimos borradores eliminados. Recuperar crea una copia independiente.</p>
 {deleted.map(x=><p key={x.id}>{x.title} <button disabled={busy} onClick={()=>void refresh(x.id)}>Recuperar</button></p>)}</details></>}
 <p role="status">{message}</p>{message&&<button disabled={busy} onClick={()=>void refresh()}>Actualizar escritorio</button>}
 </div>
}
type Question={id:number;version_id:number;subject:string;subject_id:number;grade_code:string|null;title:string;prompt:string;unit:string;manual:boolean;difficulty:string;points:string;review_status:string;competency:string;criterion:string;curriculum?:{specific_competencies?:string[];assessment_criteria?:string[]}}
type Unit={title:string;listening?:unknown;image_ids?:number[];charts?:unknown[];geometries?:unknown[]}
type Bank={items:Question[];units:Record<string,Unit>;truncated:boolean}
const uniq=(values:string[])=>Array.from(new Set(values.filter(Boolean))).sort()
const codes=(q:Question)=>q.curriculum?.specific_competencies??[q.competency]
const criteria=(q:Question)=>q.curriculum?.assessment_criteria??[q.criterion]
function shuffle<T,>(values:T[]){
 const a=[...values]
 for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}
 return a
}
export function Assemble({open}:{open:()=>void}){
 const [bank,setBank]=useState<Bank>({items:[],units:{},truncated:false})
 const [subject,choose]=useState(""),[grade,level]=useState("eso_2"),[ce,competence]=useState(""),[cr,criterion]=useState("")
 const [difficulty,diff]=useState(""),[media,resource]=useState(""),[query,search]=useState(""),[validated,validate]=useState(true)
 const [minutes,time]=useState(60),[count,size]=useState(20),[manual,quota]=useState(5),[variants,copies]=useState(1),[title,name]=useState(""),[visual,design]=useState("modern")
 const [selected,pick]=useState<Question[]>([]),[message,notify]=useState(""),[busy,lock]=useState(true),[saved,finish]=useState(false)
 const [favorites,mark]=useState<number[]>([]),[revision,rev]=useState(0),[onlyFav,filterFav]=useState(false),[grid,layout]=useState(false)
 useEffect(()=>{Promise.all([request("assembly-bank"),request("workspace/collections")]).then(([a,b])=>{
  setBank(a);choose(String(a.items[0]?.subject_id??""));mark(Array.isArray(b.content.favorites)?b.content.favorites.filter(Number.isInteger):[]);rev(b.revision)
 }).catch(e=>notify(e.message)).finally(()=>lock(false))},[])
 const pool=bank.items.filter(q=>String(q.subject_id)===subject&&(q.grade_code??"")===grade)
 const matches=pool.filter(q=>{
  const u=bank.units[q.unit]
  return (!validated||q.review_status==="validated")&&(!onlyFav||favorites.includes(q.id))&&(!ce||codes(q).includes(ce))&&(!cr||criteria(q).includes(cr))&&(!difficulty||q.difficulty===difficulty)&&(!media||(media==="audio"?u.listening:media==="visual"?u.image_ids?.length||u.charts?.length||u.geometries?.length:!u.listening))&&(q.title+" "+q.prompt+" "+u.title).toLowerCase().includes(query.trim().toLowerCase())
 })
 const available=matches.filter(q=>q.manual).length
 const normalize=(q:Question)=>q.prompt.toLowerCase().trim().replace(/\s+/g," ")
 const seen=new Set<string>(),repeated=new Set<string>()
 for(const q of pool){const k=normalize(q);if(seen.has(k))repeated.add(k);seen.add(k)}
 function generate(){
  const used=new Set<string>(),out:Question[]=[]
  for(const flag of [true,false]){
   let remaining=flag?manual:count-manual
   for(const q of shuffle(matches)){
    if(!remaining)break
    if(q.manual!==flag||used.has(normalize(q)))continue
    used.add(normalize(q));out.push(q);remaining--
   }
   if(remaining){notify("Faltan "+remaining+(flag?" preguntas abiertas":" preguntas automáticas")+" sin enunciados repetidos. Ajusta la selección.");return}
  }
  pick(out);notify("Propuesta lista. Revisa las preguntas antes de guardar.")
 }
 async function favorite(id:number){
  const next=favorites.includes(id)?favorites.filter(n=>n!==id):[...favorites,id]
  lock(true)
  try{const r=await request("workspace/collections",{revision,content:{favorites:next}},"PUT");mark(next);rev(r.revision)}
  catch(e){notify((e as Error).message)}finally{lock(false)}
 }
 const groups=Array.from(new Set(selected.map(q=>q.unit))).map(key=>({...bank.units[key],question_version_ids:selected.filter(q=>q.unit===key).map(q=>q.version_id)}))
 const maxVariants=groups.length>1?groups.length:groups[0]?.question_version_ids.length??0
 async function save(){
  lock(true)
  try{
   const code="AUTO-"+Date.now()
   const models=Array.from({length:variants},(_,i)=>{
    const letter="ABC"[i],units=groups.length>1?[...groups.slice(i),...groups.slice(0,i)]:groups.map(u=>({...u,question_version_ids:[...u.question_version_ids.slice(i),...u.question_version_ids.slice(0,i)]}))
    return {subject_id:Number(subject),grade_code:grade||null,code:code+"-"+letter,title:title.trim()+(variants>1?" · "+letter:""),visual_template:visual,units,evaluation:{mode:"training",duration_minutes:minutes,warning_minutes:[10,5,1].filter(n=>n<minutes)}}
   })
   const r=await request("assemble-drafts",{models});finish(true);notify(r.ids.length+" borradores creados. Revisa las unidades y el orden antes de validar.")
  }catch(e){notify((e as Error).message)}finally{lock(false)}
 }
 const chosen=selected.map(q=>q.id)
 return <div><h2>Generar desde el banco</h2>
 <p>Selecciona actividades o genera una propuesta desde el banco. Los modelos A, B y C usan las mismas preguntas en distinto orden.</p>
 <p role="status">{message}</p>
 {saved?<button onClick={open}>Abrir mis borradores</button>:<fieldset disabled={busy} className="flow-panel">
 <div className="guide-grid">
 <label>Materia<select value={subject} onChange={e=>{choose(e.target.value);pick([]);competence("");criterion("")}}>{Array.from(new Map(bank.items.map(q=>[q.subject_id,q.subject]))).map(([id,s])=><option key={id} value={id}>{s}</option>)}</select></label>
 <label>Nivel<select value={grade} onChange={e=>{level(e.target.value);pick([]);competence("");criterion("")}}>{uniq(["eso_2",...bank.items.map(q=>q.grade_code??"")]).map(g=><option key={g} value={g}>{gradeLabel(g)}</option>)}<option value="">Sin clasificar</option></select></label>
 <label>Buscar<input value={query} onChange={e=>search(e.target.value)}/></label>
 <label>Competencia<select value={ce} onChange={e=>{competence(e.target.value);criterion("")}}><option value="">Todas</option>{uniq(pool.flatMap(codes)).map(x=><option key={x}>{x}</option>)}</select></label>
 <label>Criterio<select value={cr} onChange={e=>criterion(e.target.value)}><option value="">Todos</option>{uniq(pool.filter(q=>!ce||codes(q).includes(ce)).flatMap(criteria)).map(x=><option key={x}>{x}</option>)}</select></label>
 <label>Dificultad<select value={difficulty} onChange={e=>diff(e.target.value)}><option value="">Todas</option><option value="basic">Básica</option><option value="intermediate">Intermedia</option><option value="advanced">Avanzada</option></select></label>
 <label>Recursos<select value={media} onChange={e=>resource(e.target.value)}><option value="">Todos</option><option value="audio">Con audio</option><option value="visual">Con gráficos o imágenes</option><option value="silent">Sin audio</option></select></label>
 </div>
 <label><input type="checkbox" checked={validated} onChange={e=>{validate(e.target.checked);pick([])}}/> Solo validadas · desmarca para practicar con borradores</label>
 <label><input type="checkbox" checked={onlyFav} onChange={e=>filterFav(e.target.checked)}/> Solo favoritas</label>
 <p>{matches.length} compatibles · {available} abiertas · {matches.length-available} automáticas</p>
 <small>Se usan las últimas versiones disponibles y los recursos de tus borradores. Se omiten paquetes importados sin contexto recuperable y unidades con reglas de puntuación conjunta. {bank.truncated&&"Límite de 2000 preguntas recientes."}</small>
 <div className="guide-grid">
 <label>Total de preguntas<input type="number" min={1} max={100} value={count} onChange={e=>size(Number(e.target.value))}/></label>
 <label>De ellas, abiertas<input type="number" min={0} max={count} value={manual} onChange={e=>quota(Number(e.target.value))}/></label></div>
 <button className="flow-primary" disabled={![count,manual].every(Number.isInteger)||count<1||count>100||manual<0||manual>count} onClick={generate}>Proponer selección</button>{" "}
 <button onClick={()=>layout(!grid)}>{grid?"Vista de lista":"Vista de tarjetas"}</button>
 <details><summary>Elegir manualmente · {matches.length} preguntas</summary>
 <div className={grid?"resource-grid":""}>{matches.slice(0,100).map(q=><article key={q.id}>
 <label><input type="checkbox" checked={chosen.includes(q.id)} onChange={()=>pick(chosen.includes(q.id)?selected.filter(x=>x.id!==q.id):[...selected,q])}/> {q.title}</label>
 <p>{q.prompt}</p><small>{bank.units[q.unit].title} · {q.manual?"Manual":"Automática"} {repeated.has(normalize(q))&&"· Enunciado repetido"}</small>{" "}
 <button onClick={()=>void favorite(q.id)} aria-pressed={favorites.includes(q.id)}>{favorites.includes(q.id)?"★ Favorita":"☆ Guardar favorita"}</button></article>)}</div>{matches.length>100&&<p>Mostrando las primeras 100. Acota con los filtros.</p>}</details>
 {selected.length>0&&<><h3>Revisar · {selected.length} preguntas · {groups.length} unidades · {selected.reduce((a,q)=>a+Number(q.points),0)} puntos</h3>
 {selected.map(q=><p key={q.id}>{q.prompt} · {q.points} pt · {q.review_status==="validated"?"Validada":"Revisar"} <button onClick={()=>pick(selected.filter(x=>x.id!==q.id))}>Quitar</button></p>)}
 <div className="guide-grid"><label>Título<input maxLength={150} value={title} onChange={e=>name(e.target.value)}/></label>
 <label>Minutos<input type="number" min={5} max={240} value={minutes} onChange={e=>time(Number(e.target.value))}/></label>
 <label>Modelos<select value={variants} onChange={e=>copies(Number(e.target.value))}>{[1,2,3].map(n=><option key={n} value={n}>{n}</option>)}</select></label>
 <label>Diseño<select value={visual} onChange={e=>design(e.target.value)}><option value="modern">Moderno</option><option value="classic">Clásico</option></select></label></div>
 {variants>maxVariants&&<p>No hay suficientes órdenes distintos para esos modelos.</p>}
 <button className="flow-primary" disabled={!title.trim()||!Number.isInteger(minutes)||minutes<5||minutes>240||groups.length>20||selected.length>100||variants>maxVariants} onClick={()=>void save()}>Crear borradores</button></>}
 </fieldset>}</div>
}

type Member={id:number;idea_id:string}
type Model={version_id:number;title:string;code:string;version:number;grade_code:string|null;duration_minutes:number;visual_template?:string}
type Group={id:number;name:string;grade_code:string|null;start_year:number}
export function Plan({next}:{next:()=>void}){
 const [models,list]=useState<Model[]>([]),[groups,set]=useState<Group[]>([]),[staff,assign]=useState<Member[]>([]),[correctors,add]=useState<Member[]>([])
 const [version,choose]=useState(0),[ids,pick]=useState<number[]>([]),[date,schedule]=useState(""),[visual,design]=useState("modern")
 const [app,apply]=useState(0),[corr,correct]=useState(0),[title,name]=useState(""),[part,section]=useState("Parte 1")
 const [review,check]=useState(false),[busy,lock]=useState(true),[message,notify]=useState(""),[created,finish]=useState<number[]>([])
 useEffect(()=>{Promise.all(["exam-models?published_only=true","convocations/catalog","convocations/applicators","correctors"].map(p=>request(p))).then(([a,b,c,d])=>{
  list(a.models.filter((m:{publication_status:string})=>m.publication_status==="published"));set(b.groups);assign(c.teachers);add(d.teachers)
 }).catch(e=>notify(e.message)).finally(()=>lock(false))},[])
 const model=models.find(m=>m.version_id===version)
 const compatible=groups.filter(g=>!model?.grade_code||g.grade_code===model.grade_code)
 async function save(){
  lock(true)
  try{const r=await request("convocations/plan",{group_ids:ids,version_id:version,title,part,scheduled_at:new Date(date).toISOString(),applicator:app,corrector:corr||null,visual_template:visual});finish(r.ids);notify("Convocatorias en borrador · "+r.ids.join(", "))}
  catch(e){notify((e as Error).message)}finally{lock(false)}
 }
 return <div><h3>Asignar responsables al programar</h3><p role="status">{message}</p>
 {created.length?<><p>En cada grupo, genera y reparte las tarjetas desde Preparación. Comprueba los tiempos antes de abrir el acceso.</p><button onClick={next}>Ver convocatorias</button></>:<>
 <p>Se creará una convocatoria por grupo. El acceso seguirá cerrado hasta que se abra expresamente.</p>
 {!busy&&!models.length&&<p>No hay modelos publicados. Revisa las preguntas y los recursos en el constructor y completa la publicación del modelo.</p>}
 <fieldset className="flow-panel" disabled={busy||review}><legend>1 · Modelo y horario</legend>
 <label>Versión publicada<select disabled={!models.length} value={version} onChange={e=>{const v=Number(e.target.value),m=models.find(x=>x.version_id===v);choose(v);pick([]);design(m?.visual_template??"modern");name(m?.title??"")}}><option value={0}>Selecciona un modelo</option>{models.map(m=><option key={m.version_id} value={m.version_id}>{m.title} · v{m.version} · {m.duration_minutes} min</option>)}</select></label>
 <div className="guide-grid">
 <label>Título<input maxLength={160} value={title} onChange={e=>name(e.target.value)}/></label>
 <label>Parte<input maxLength={80} value={part} onChange={e=>section(e.target.value)}/></label>
 <label>Fecha y hora local<input type="datetime-local" value={date} onChange={e=>schedule(e.target.value)}/></label>
 <label>Diseño<select value={visual} onChange={e=>design(e.target.value)}><option value="modern">Moderno</option><option value="classic">Clásico · tipo Junta</option></select></label></div>
 </fieldset>
 <fieldset className="flow-panel" disabled={!model||review||busy}><legend>2 · Grupos y responsables</legend>
 {!compatible.length&&<p>No hay grupos compatibles en el curso activo.</p>}
 <div className="guide-grid">{compatible.map(g=><label key={g.id}><input type="checkbox" checked={ids.includes(g.id)} onChange={e=>pick(e.target.checked?[...ids,g.id]:ids.filter(x=>x!==g.id))}/> {g.name} · {g.start_year}-{g.start_year+1}</label>)}</div>
 <label>Aplicador<select value={app} onChange={e=>apply(Number(e.target.value))}><option value={0}>Selecciona una cuenta activa</option>{staff.map(s=><option key={s.id} value={s.id}>{s.idea_id}</option>)}</select></label>
 <label>Corrector<select value={corr} onChange={e=>correct(Number(e.target.value))}><option value={0}>Asignar después</option>{correctors.map(s=><option key={s.id} value={s.id}>{s.idea_id}</option>)}</select></label></fieldset>
 {review?<article><h3>3 · Confirmación</h3><p>{title} · {part} · {new Date(date).toLocaleString("es-ES")} · {model?.duration_minutes} min</p><p>{groups.filter(g=>ids.includes(g.id)).map(g=>g.name).join(", ")}</p>
 <button disabled={busy} onClick={()=>check(false)}>Modificar</button> <button className="flow-primary" disabled={busy} onClick={()=>void save()}>Crear {ids.length} convocatorias en borrador</button></article>:<button className="flow-primary" disabled={busy||!app||!ids.length||!date||!title.trim()||!part.trim()||!model} onClick={()=>check(true)}>Revisar planificación</button>}
 </>}</div>
}
