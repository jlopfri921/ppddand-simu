import {useEffect,useState} from "react";
type Detail={max_score?:number;unit_title?:string|null;stimulus_text?:string;prompt:string;answer:string;rubric:{title:string;criteria:{title:string;levels:{label:string;descriptor:string;points:string}[]}[]};levels:number[]|null;revision:number};
export default function ManualCorrection({cid,pos,qid,onSaved}:{cid:number;pos:number;qid:string;onSaved:()=>Promise<void>}){
 const [detail,setDetail]=useState<Detail|null>(null),[levels,setLevels]=useState<number[]>([]),[message,setMessage]=useState(""),[busy,setBusy]=useState(false);
 const path="/api/teacher/convocations/"+cid+"/correction/"+pos+"/"+encodeURIComponent(qid);
 async function api(body?:unknown){const r=await fetch(path,{method:body===undefined?"GET":"PUT",headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Corrección no disponible");return d}
 async function load(){const d:Detail=await api();setDetail(d);setLevels(d.levels??d.rubric.criteria.map(()=>-1))}
 useEffect(()=>{load().catch(e=>setMessage(e.message))},[cid,pos,qid]);
 async function save(){if(!detail)return;setBusy(true);setMessage("");try{await api({levels,expected_revision:detail.revision});await load();await onSaved();setMessage("Corrección guardada")}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false)}}
 const total=detail?.rubric.criteria.reduce((s,c,i)=>s+(levels[i]>=0?Number(c.levels[levels[i]].points):0),0)??0;
 const rubricMaximum=detail?.rubric.criteria.reduce((s,c)=>s+Number(c.levels[c.levels.length-1].points),0)??0;
 const maximum=detail?.max_score??rubricMaximum;
 const weighted=rubricMaximum>0?total*maximum/rubricMaximum:0;
 return <div><h4>Corrección manual · Plaza {pos} · {qid}</h4><p role="status">{message}</p>{detail&&<>{detail.unit_title&&<h5>{detail.unit_title}</h5>}{detail.stimulus_text&&<><h5>Estímulo</h5><p style={{whiteSpace:"pre-wrap"}}>{detail.stimulus_text}</p></>}<h5>Enunciado</h5><p>{detail.prompt}</p><h5>Respuesta ficticia</h5><p style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{detail.answer}</p><h5>{detail.rubric.title}</h5>{detail.rubric.criteria.map((c,i)=><fieldset key={i} disabled={busy}><legend>{c.title}</legend>{c.levels.map((l,j)=><label key={j} className="role-option"><input type="radio" name={"criterion-"+i} checked={levels[i]===j} onChange={()=>setLevels(x=>x.map((v,k)=>k===i?j:v))}/>{l.label} · {l.points} puntos — {l.descriptor}</label>)}</fieldset>)}<p>Puntuación provisional: {weighted.toFixed(2)} / {maximum.toFixed(2)}</p><button disabled={busy||levels.some(n=>n<0)} onClick={()=>void save()}>Guardar corrección</button> <button disabled={busy} onClick={()=>void load().catch(e=>setMessage(e.message))}>Recargar versión del servidor</button></>}</div>
}
