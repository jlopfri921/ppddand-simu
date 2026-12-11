import {useEffect,useState} from "react";
type Status="draft"|"in_review"|"validated"|"archived";
type Event={actor_id:number;previous_status:Status;next_status:Status;note:string;created_at:string};
type Review={version:{id:number;review_status:Status;owner_id:number};events:Event[];user_id:number};
const labels:Record<Status,string>={draft:"Borrador",in_review:"En revisión",validated:"Validada",archived:"Archivada"};
async function request(vid:number,body?:unknown){
 const r=await fetch("/api/teacher/bank/questions/versions/"+vid+"/review",{method:body===undefined?"GET":"POST",headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Operación no disponible");return d;
}
export default function QuestionReview({vid,onChanged}:{vid:number;onChanged:()=>void}){
 const [data,setData]=useState<Review|null>(null),[note,setNote]=useState(""),[busy,setBusy]=useState(false),[message,setMessage]=useState("");
 useEffect(()=>{let active=true;request(vid).then(d=>{if(active)setData(d)}).catch(e=>{if(active)setMessage(e.message)});return()=>{active=false}},[vid]);
 async function transition(next:Status){
  if(!data||busy)return;
  if(next!=="in_review"&&!note.trim()){setMessage("Escriba una justificación.");return}
  if(!window.confirm("¿Confirmar cambio a "+labels[next]+"?"))return;
  setBusy(true);setMessage("");
  try{await request(vid,{expected_status:data.version.review_status,next_status:next,note});setNote("");setData(await request(vid));onChanged();setMessage("Decisión registrada.")}catch(e){setMessage(e instanceof Error?e.message:"Error de revisión");try{setData(await request(vid))}catch{}}finally{setBusy(false)}
 }
 const status=data?.version.review_status,own=data?.version.owner_id===data?.user_id;
 return <section><h4>Revisión pedagógica de la versión</h4><p role="status">{message}</p>{!data?<p>Consulte el estado de revisión.</p>:<><p>Estado: <strong>{labels[data.version.review_status]}</strong></p><p>{own?"Pregunta propia. La validación corresponde a otro gestor.":"Pregunta de otro gestor."}</p>{((own&&(status==="draft"||status==="validated"))||(!own&&status==="in_review"))&&<><label>Observaciones o justificación<textarea maxLength={4000} value={note} disabled={busy} onChange={e=>setNote(e.target.value)}/></label>{own&&status==="draft"&&<button type="button" disabled={busy} onClick={()=>void transition("in_review")}>Solicitar revisión</button>}{!own&&status==="in_review"&&<><button type="button" disabled={busy||!note.trim()} onClick={()=>void transition("validated")}>Validar pregunta</button><button type="button" disabled={busy||!note.trim()} onClick={()=>void transition("draft")}>Devolver con observaciones</button></>}{own&&(status==="draft"||status==="validated")&&<button type="button" disabled={busy||!note.trim()} onClick={()=>void transition("archived")}>Archivar versión</button>}</>}<h5>Historial de decisiones</h5>{!data.events.length?<p>Sin actuaciones registradas.</p>:<ol>{data.events.map((e,i)=><li key={i}><strong>{labels[e.previous_status]} → {labels[e.next_status]}</strong><p>Gestor {e.actor_id} · {new Date(e.created_at).toLocaleString("es-ES")}</p><p style={{whiteSpace:"pre-wrap"}}>{e.note||"Sin observaciones"}</p></li>)}</ol>}</>}</section>
}
