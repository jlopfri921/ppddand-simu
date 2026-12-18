import {useEffect,useState} from "react";
type Event={id:number;actor_id:number;status:string;note:string;created_at:string};
type Data={status:string;blockers:string[];events:Event[];user_id:number};
const labels:Record<string,string>={technical_only:"Validación técnica",in_review:"En revisión",approved:"Aprobado",published:"Publicado internamente",returned:"Devuelto",archived:"Archivado"};
async function request(vid:number,body?:unknown){
 const r=await fetch("/api/teacher/exam-models/versions/"+vid+"/publication",{method:body===undefined?"GET":"POST",headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:d.detail?.blockers?.join("; ")??"Operación no disponible");return d;
}
export default function ExamPublication({vid,onChanged}:{vid:number;onChanged:()=>void}){
 const [data,setData]=useState<Data|null>(null),[busy,setBusy]=useState(false),[note,setNote]=useState(""),[message,setMessage]=useState("");
 useEffect(()=>{let active=true;request(vid).then(d=>{if(active)setData(d)}).catch(e=>{if(active)setMessage(e.message)});return()=>{active=false}},[vid]);
 async function decide(status:string){if(!data||busy||!note.trim()||!window.confirm("¿Confirmar "+labels[status]+"?"))return;setBusy(true);try{await request(vid,{status,note,expected_event_id:data.events[0]?.id??null});setData(await request(vid));setNote("");setMessage("Decisión registrada");onChanged()}catch(e){setMessage(e instanceof Error?e.message:"Error");try{setData(await request(vid))}catch{}}finally{setBusy(false)}}
 const allowed:Record<string,string[]>={technical_only:["in_review"],returned:["in_review","archived"],in_review:["approved","returned"],approved:["published","returned","archived"],published:["archived"],archived:[]};
 const actions=data?(allowed[data.status]??[]).filter(s=>!(data.status==="in_review"&&data.events[0]?.actor_id===data.user_id&&["approved","returned"].includes(s))):[];
 return <section><h4>Aprobación y publicación interna</h4><p>Procedimiento interno del simulador, no certificación oficial.</p><p role="status">{message}</p>{data&&<><p>Estado: <strong>{labels[data.status]??data.status}</strong></p><h5>Comprobaciones de dependencias</h5>{data.blockers.length?<ul>{data.blockers.map((b,i)=><li key={i}>{b}</li>)}</ul>:<p>Sin bloqueos de preguntas o recursos detectados.</p>}{actions.length>0&&<><label>Justificación<textarea maxLength={4000} value={note} onChange={e=>setNote(e.target.value)}/></label>{actions.map(s=><button type="button" key={s} disabled={busy||!note.trim()||(["approved","published"].includes(s)&&data.blockers.length>0)} onClick={()=>void decide(s)}>{labels[s]}</button>)}</>}<h5>Historial de decisiones</h5>{data.events.map(e=><details key={e.id}><summary>{labels[e.status]} · Gestor {e.actor_id} · {new Date(e.created_at).toLocaleString("es-ES")}</summary><p>{e.note}</p></details>)}</>}</section>
}
