import {useEffect,useRef,useState} from "react";
type ImageCandidate={object_id:string;path:string;page:number;width:number|null;height:number|null;association:string};
type AudioCandidate={object_id:string;path:string;duration_seconds:number;detected_format:string;association:string};
type MediaIndex={images:ImageCandidate[];audio:AudioCandidate[];publication_allowed:false};
type Preview={kind:"images"|"audio";url:string;path:string};
async function checked(response:Response){
 if(!response.ok){const d=await response.json().catch(()=>({}));throw Error(typeof d.detail==="string"?d.detail:"Recurso privado no disponible")}
 return response;
}
export default function ReleasedMediaPreview({lot,candidate,revision,canTransfer}:{lot:number;candidate:number;revision:number;canTransfer:boolean}){
 const base="/api/teacher/released-imports/"+lot+"/candidates/"+candidate+"/media";
 const [index,setIndex]=useState<MediaIndex|null>(null),[preview,setPreview]=useState<Preview|null>(null),[busy,setBusy]=useState(false),[message,setMessage]=useState("");
 const [selected,setSelected]=useState<{kind:"images"|"audio";item:ImageCandidate|AudioCandidate}|null>(null);
 const [subjects,setSubjects]=useState<{id:number;name:string}[]>([]);
 const [subject,setSubject]=useState(0),[title,setTitle]=useState(""),[description,setDescription]=useState(""),[transcript,setTranscript]=useState(""),[justification,setJustification]=useState(""),[association,setAssociation]=useState(false),[rights,setRights]=useState(false);
 const [transferred,setTransferred]=useState<Record<string,number>>({});
 const controller=useRef<AbortController|null>(null),urlRef=useRef<string|null>(null);
 function release(){if(urlRef.current){URL.revokeObjectURL(urlRef.current);urlRef.current=null}}
 useEffect(()=>()=>{controller.current?.abort();release()},[base]);
 async function act(fn:(signal:AbortSignal)=>Promise<void>){
  controller.current?.abort();const abort=new AbortController();controller.current=abort;setBusy(true);setMessage("");
  try{await fn(abort.signal)}catch(e){if(!abort.signal.aborted)setMessage(e instanceof Error?e.message:"Error de previsualización")}
  finally{if(!abort.signal.aborted)setBusy(false)}
 }
 async function load(signal:AbortSignal){
  const r=await checked(await fetch(base,{cache:"no-store",signal}));
  const d:MediaIndex=await r.json();
  if(d.publication_allowed!==false||!Array.isArray(d.images)||!Array.isArray(d.audio))throw Error("Índice privado no válido");
  if(signal.aborted)return;
  release();setPreview(null);setIndex(d);
 }
 async function open(kind:"images"|"audio",item:ImageCandidate|AudioCandidate,signal:AbortSignal){
  if(!/^[a-f0-9]{64}$/.test(item.object_id))throw Error("Identificador de recurso no válido");
  const r=await checked(await fetch(base+"/"+kind+"/"+item.object_id,{cache:"no-store",signal}));
  const blob=await r.blob();
  if(blob.type!==(kind==="images"?"image/png":"audio/mpeg"))throw Error("Formato de previsualización inesperado");
  if(signal.aborted)return;
  release();const url=URL.createObjectURL(blob);urlRef.current=url;setPreview({kind,url,path:item.path});
 }
 async function prepare(kind:"images"|"audio",item:ImageCandidate|AudioCandidate,signal:AbortSignal){
  const r=await checked(await fetch("/api/teacher/convocations/catalog",{cache:"no-store",signal}));
  const d=await r.json();if(signal.aborted)return;
  setSubjects(d.subjects);setSubject(0);setTitle(item.path.split("/").pop()?.slice(0,160)??"");setDescription("");setTranscript("");setJustification("");setAssociation(false);setRights(false);setSelected({kind,item});
 }
 async function transfer(signal:AbortSignal){
  if(!selected||!canTransfer||!association||!rights||!subject||!title.trim()||!description.trim()||justification.trim().length<12||(selected.kind==="audio"&&!transcript.trim()))throw Error("Complete las comprobaciones y los datos obligatorios");
  if(!window.confirm("¿Incorporar este recurso a la biblioteca docente? Requiere revisión independiente."))return;
  const {kind,item}=selected;
  const r=await checked(await fetch(base+"/"+kind+"/"+item.object_id+"/transfer",{method:"POST",headers:{"Content-Type":"application/json"},cache:"no-store",signal,body:JSON.stringify({expected_revision:revision,subject_id:subject,title:title.trim(),description:description.trim(),transcript:transcript.trim(),justification:justification.trim(),association_confirmed:true,rights_confirmed:true})}));
  const d=await r.json();if(signal.aborted)return;
  setTransferred(old=>({...old,[kind+":"+item.object_id]:d.id}));setSelected(null);setMessage("Recurso "+d.id+" incorporado a la biblioteca. Pendiente de revisión independiente.");
 }
 function transferButton(kind:"images"|"audio",item:ImageCandidate|AudioCandidate){
  const id=transferred[kind+":"+item.object_id];
  return id?<span> · Incorporado: recurso {id}</span>:<button type="button" disabled={busy||!canTransfer} onClick={()=>void act(signal=>prepare(kind,item,signal))}>Transferir a biblioteca</button>;
 }
 return <section><h5>Recursos multimedia privados</h5><p>Las imágenes corresponden a páginas referenciadas. Los audios pertenecen al archivo de origen y su relación con la pregunta requiere comprobación docente. Escuchar un audio aquí no consume reproducciones del simulacro.</p><button disabled={busy} onClick={()=>void act(load)}>{index?"Actualizar recursos":"Consultar imágenes y audios"}</button><p role="status">{message}</p>
 {index&&<><h6>Imágenes candidatas ({index.images.length})</h6>{!index.images.length&&<p>No hay imágenes indexadas para estas páginas.</p>}<ul>{index.images.map((item,i)=><li key={i}>{item.path} · página {item.page}{item.width&&item.height?" · "+item.width+" × "+item.height:""} <button disabled={busy} onClick={()=>void act(signal=>open("images",item,signal))}>Ver imagen</button> {transferButton("images",item)}</li>)}</ul>
 <h6>Audios candidatos del archivo ({index.audio.length})</h6>{!index.audio.length&&<p>No hay audios compatibles indexados para este origen.</p>}<ul>{index.audio.map((item,i)=><li key={i}>{item.path} · {Math.round(item.duration_seconds)} s · {item.detected_format.toUpperCase()} <button disabled={busy} onClick={()=>void act(signal=>open("audio",item,signal))}>Preparar escucha</button> {transferButton("audio",item)}</li>)}</ul></>}
 {!canTransfer&&<p>La transferencia requiere revisión favorable, derechos permitidos y variante clasificada.</p>}
 {selected&&canTransfer&&<form onSubmit={e=>{e.preventDefault();void act(transfer)}}><fieldset disabled={busy}><legend>Transferir {selected.kind==="images"?"imagen":"audio"} a biblioteca</legend><p>{selected.item.path}</p><label>Materia<select required value={subject} onChange={e=>setSubject(Number(e.target.value))}><option value={0} disabled>Seleccione</option>{subjects.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label><label>Título<input required maxLength={160} value={title} onChange={e=>setTitle(e.target.value)}/></label><label>Descripción accesible<textarea required maxLength={2000} value={description} onChange={e=>setDescription(e.target.value)}/></label>{selected.kind==="audio"&&<label>Transcripción fiel<textarea required maxLength={12000} value={transcript} onChange={e=>setTranscript(e.target.value)}/></label>}<label>Justificación y evidencia de autorización<textarea required minLength={12} maxLength={2000} value={justification} onChange={e=>setJustification(e.target.value)}/></label><label><input type="checkbox" required checked={association} onChange={e=>setAssociation(e.target.checked)}/> He comprobado la asociación con esta pregunta.</label><label><input type="checkbox" required checked={rights} onChange={e=>setRights(e.target.checked)}/> He comprobado los derechos de uso de este recurso concreto.</label><button disabled={busy||!association||!rights||!subject||!title.trim()||!description.trim()||justification.trim().length<12||(selected.kind==="audio"&&!transcript.trim())}>Incorporar recurso</button> <button type="button" onClick={()=>setSelected(null)}>Cancelar</button></fieldset></form>}
 {preview&&<figure><figcaption>{preview.path} · asociación pendiente de confirmar</figcaption>{preview.kind==="images"?<img src={preview.url} alt="Recurso gráfico original candidato a revisión" style={{maxWidth:"100%",height:"auto"}}/>:<audio key={preview.url} controls preload="metadata" src={preview.url} style={{maxWidth:"100%"}}/>}<button disabled={busy} onClick={()=>{release();setPreview(null)}}>Cerrar recurso</button></figure>}
 </section>
}
