import {useEffect,useState} from "react";
type Event={id:number;reviewer_id:number;decision:string;checklist:Record<string,string>;note:string;created_at:string};
type Data={criteria:Record<string,string>;events:Event[];can_review:boolean};
async function request(mid:number,body?:unknown){
 const r=await fetch("/api/teacher/bank/media/"+mid+"/review",{method:body===undefined?"GET":"POST",headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Operación no disponible");return d;
}
export default function MediaReview({mid}:{mid:number}){
 const [data,setData]=useState<Data|null>(null),[checks,setChecks]=useState<Record<string,string>>({}),[note,setNote]=useState(""),[busy,setBusy]=useState(false),[message,setMessage]=useState("");
 useEffect(()=>{let alive=true;request(mid).then(d=>{if(alive)setData(d)}).catch(e=>{if(alive)setMessage(e.message)});return()=>{alive=false}},[mid]);
 async function decide(decision:string){
  if(!data||busy||!window.confirm("¿Registrar decisión de revisión?"))return;
  setBusy(true);try{await request(mid,{decision,checklist:checks,note,expected_review_id:data.events[0]?.id??null});setData(await request(mid));setChecks({});setNote("");setMessage("Revisión registrada")}catch(e){setMessage(e instanceof Error?e.message:"Error de revisión");try{setData(await request(mid))}catch{}}finally{setBusy(false)}
 }
 return <section><h4>Control lingüístico y multimedia</h4><p>Evaluación humana del recurso exacto. No modifica el archivo ni certifica automáticamente la pronunciación.</p><p role="status">{message}</p>{data&&<><p>Estado: {data.events[0]?.decision==="validated"?"Validado":data.events.length?"Requiere mejoras":"Sin revisión"}</p>{data.can_review?<><fieldset disabled={busy}><legend>Comprobaciones</legend>{Object.entries(data.criteria).map(([k,label])=><label key={k}>{label}<select value={checks[k]??""} onChange={e=>setChecks(old=>{const n={...old};if(e.target.value)n[k]=e.target.value;else delete n[k];return n})}><option value="">Pendiente</option><option value="pass">Conforme</option><option value="fail">Requiere mejora</option></select></label>)}</fieldset><label>Justificación<textarea maxLength={4000} value={note} onChange={e=>setNote(e.target.value)}/></label><button type="button" disabled={busy||!note.trim()||Object.keys(data.criteria).some(k=>checks[k]!=="pass")} onClick={()=>void decide("validated")}>Validar recurso</button><button type="button" disabled={busy||!note.trim()} onClick={()=>void decide("needs_changes")}>Solicitar mejoras</button></>:<p>El autor no puede revisar su propio recurso.</p>}<h5>Historial</h5>{data.events.map(e=><details key={e.id}><summary>{e.decision==="validated"?"Validado":"Requiere mejoras"} · Gestor {e.reviewer_id} · {new Date(e.created_at).toLocaleString("es-ES")}</summary><p>{e.note}</p><ul>{Object.entries(e.checklist).map(([k,v])=><li key={k}>{data.criteria[k]??k}: {v==="pass"?"Conforme":"Requiere mejora"}</li>)}</ul></details>)}</>}</section>
}
