import {useEffect,useRef,useState} from "react";
type ImageCandidate={object_id:string;path:string;page:number;width:number|null;height:number|null;association:string};
type AudioCandidate={object_id:string;path:string;duration_seconds:number;detected_format:string;association:string};
type MediaIndex={images:ImageCandidate[];audio:AudioCandidate[];publication_allowed:false};
type Preview={kind:"images"|"audio";url:string;path:string};
async function checked(response:Response){
 if(!response.ok){const d=await response.json().catch(()=>({}));throw Error(typeof d.detail==="string"?d.detail:"Recurso privado no disponible")}
 return response;
}
export default function ReleasedMediaPreview({lot,candidate}:{lot:number;candidate:number}){
 const base="/api/teacher/released-imports/"+lot+"/candidates/"+candidate+"/media";
 const [index,setIndex]=useState<MediaIndex|null>(null),[preview,setPreview]=useState<Preview|null>(null),[busy,setBusy]=useState(false),[message,setMessage]=useState("");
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
 return <section><h5>Recursos multimedia privados</h5><p>Las imágenes corresponden a páginas referenciadas. Los audios pertenecen al archivo de origen y su relación con la pregunta requiere comprobación docente. Escuchar un audio aquí no consume reproducciones del simulacro.</p><button disabled={busy} onClick={()=>void act(load)}>{index?"Actualizar recursos":"Consultar imágenes y audios"}</button><p role="status">{message}</p>
 {index&&<><h6>Imágenes candidatas ({index.images.length})</h6>{!index.images.length&&<p>No hay imágenes indexadas para estas páginas.</p>}<ul>{index.images.map((item,i)=><li key={i}>{item.path} · página {item.page}{item.width&&item.height?" · "+item.width+" × "+item.height:""} <button disabled={busy} onClick={()=>void act(signal=>open("images",item,signal))}>Ver imagen</button></li>)}</ul>
 <h6>Audios candidatos del archivo ({index.audio.length})</h6>{!index.audio.length&&<p>No hay audios compatibles indexados para este origen.</p>}<ul>{index.audio.map((item,i)=><li key={i}>{item.path} · {Math.round(item.duration_seconds)} s · {item.detected_format.toUpperCase()} <button disabled={busy} onClick={()=>void act(signal=>open("audio",item,signal))}>Preparar escucha</button></li>)}</ul></>}
 {preview&&<figure><figcaption>{preview.path} · asociación pendiente de confirmar</figcaption>{preview.kind==="images"?<img src={preview.url} alt="Recurso gráfico original candidato a revisión" style={{maxWidth:"100%",height:"auto"}}/>:<audio key={preview.url} controls preload="metadata" src={preview.url} style={{maxWidth:"100%"}}/>}<button disabled={busy} onClick={()=>{release();setPreview(null)}}>Cerrar recurso</button></figure>}
 </section>
}
