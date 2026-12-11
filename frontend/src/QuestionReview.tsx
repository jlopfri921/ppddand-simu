import {useEffect,useState} from "react";
type Status="draft"|"in_review"|"validated"|"archived";
type Event={actor_id:number;previous_status:Status;next_status:Status;note:string;created_at:string};
type Review={version:{id:number;review_status:Status;owner_id:number};events:Event[];user_id:number;assignment?:{reviewer_id:number;idea_id:string;assigned_at:string}|null};
const labels:Record<Status,string>={draft:"Borrador",in_review:"En revisión",validated:"Validada",archived:"Archivada"};
async function request(vid:number,body?:unknown){
 const r=await fetch("/api/teacher/bank/questions/versions/"+vid+"/review",{method:body===undefined?"GET":"POST",headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Operación no disponible");return d;
}
export default function QuestionReview({vid,onChanged}:{vid:number;onChanged:()=>void}){
 const [data,setData]=useState<Review|null>(null),[note,setNote]=useState(""),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[reviewers,setReviewers]=useState<{id:number;idea_id:string}[]>([]),[reviewer,setReviewer]=useState(0);
 useEffect(()=>{let active=true;request(vid).then(d=>{if(active)setData(d)}).catch(e=>{if(active)setMessage(e.message)});return()=>{active=false}},[vid]);
 async function transition(next:Status){
  if(!data||busy)return;
  if(next!=="in_review"&&!note.trim()){setMessage("Escriba una justificación.");return}
  if(!window.confirm("¿Confirmar cambio a "+labels[next]+"?"))return;
  setBusy(true);setMessage("");
  try{await request(vid,{expected_status:data.version.review_status,next_status:next,note});setNote("");setData(await request(vid));onChanged();setMessage("Decisión registrada.")}catch(e){setMessage(e instanceof Error?e.message:"Error de revisión");try{setData(await request(vid))}catch{}}finally{setBusy(false)}
 }
 const status=data?.version.review_status,own=data?.version.owner_id===data?.user_id;
 const canDecide=!data?.assignment||data.assignment.reviewer_id===data.user_id;
 async function assign(){if(!data||!reviewer||busy)return;setBusy(true);try{const r=await fetch("/api/teacher/bank/questions/versions/"+vid+"/reviewer",{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({reviewer_id:reviewer,expected_reviewer_id:data.assignment?.reviewer_id??null})});const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Asignación no disponible");setData(await request(vid));setMessage("Revisor asignado.")}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false)}}
 async function candidates(){try{const r=await fetch("/api/teacher/bank/questions/versions/"+vid+"/reviewers",{cache:"no-store"});const d=await r.json();if(!r.ok)throw Error("No se pudieron consultar revisores");setReviewers(d.reviewers);setMessage(d.reviewers.length?"Seleccione un gestor disponible.":"No hay otro gestor activo.")}catch(e){setMessage(e instanceof Error?e.message:"Error")}}

 return <section><h4>Revisión pedagógica de la versión</h4><p role="status">{message}</p>{!data?<p>Consulte el estado de revisión.</p>:<><p>Estado: <strong>{labels[data.version.review_status]}</strong></p><p>{own?"Pregunta propia. La validación corresponde a otro gestor.":"Pregunta de otro gestor."}</p><p>Revisor: {data.assignment?.idea_id??"Sin asignación específica"}</p>{own&&status==="in_review"&&<><button type="button" disabled={busy} onClick={()=>void candidates()}>Consultar revisores</button>{reviewers.length>0&&<><label>Revisor<select value={reviewer} onChange={e=>setReviewer(Number(e.target.value))}><option value={0}>Seleccione</option>{reviewers.map(r=><option key={r.id} value={r.id}>{r.idea_id}</option>)}</select></label><button type="button" disabled={busy||!reviewer} onClick={()=>void assign()}>Asignar revisor</button></>}</>}{((own&&(status==="draft"||status==="validated"))||(!own&&status==="in_review"&&canDecide))&&<><label>Observaciones o justificación<textarea maxLength={4000} value={note} disabled={busy} onChange={e=>setNote(e.target.value)}/></label>{own&&status==="draft"&&<button type="button" disabled={busy} onClick={()=>void transition("in_review")}>Solicitar revisión</button>}{!own&&status==="in_review"&&canDecide&&<><button type="button" disabled={busy||!note.trim()} onClick={()=>void transition("validated")}>Validar pregunta</button><button type="button" disabled={busy||!note.trim()} onClick={()=>void transition("draft")}>Devolver con observaciones</button></>}{own&&(status==="draft"||status==="validated")&&<button type="button" disabled={busy||!note.trim()} onClick={()=>void transition("archived")}>Archivar versión</button>}</>}<h5>Historial de decisiones</h5>{!data.events.length?<p>Sin actuaciones registradas.</p>:<ol>{data.events.map((e,i)=><li key={i}><strong>{labels[e.previous_status]} → {labels[e.next_status]}</strong><p>Gestor {e.actor_id} · {new Date(e.created_at).toLocaleString("es-ES")}</p><p style={{whiteSpace:"pre-wrap"}}>{e.note||"Sin observaciones"}</p></li>)}</ol>}</>}</section>
}
