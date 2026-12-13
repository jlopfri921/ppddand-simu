import {useState,useRef} from "react";
type Preview={title:string;code:string;subject:string;questions:number;units:number;rubrics:number;images:number};
function inspect(value:unknown):Preview{
 if(!value||typeof value!=="object")throw Error("El archivo debe contener un objeto JSON.");
 const p=value as Record<string,any>,b=p.package;
 if(p.schema_version!==1||typeof p.title!=="string"||typeof p.code!=="string"||!b||![2,3].includes(b.schema_version)||typeof b.subject_code!=="string"||b.rights_confirmed!==true||!Array.isArray(b.questions)||!Array.isArray(p.units))throw Error("Formato de prueba completa incompatible.");
 if(b.questions.length<1||b.questions.length>100||p.units.length<1||p.units.length>20)throw Error("Se requieren entre 1 y 100 preguntas y entre 1 y 20 unidades.");
 return {title:p.title,code:p.code,subject:b.subject_code,questions:b.questions.length,units:p.units.length,rubrics:Object.keys(b.rubrics??{}).length,images:Object.keys(b.images??{}).length};
}
export default function ExamPackageImport({onImported,disabled=false}:{onImported:(id:number)=>void;disabled?:boolean}){
 const [preview,setPreview]=useState<Preview|null>(null),[raw,setRaw]=useState(""),[confirmed,setConfirmed]=useState(false),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[created,setCreated]=useState<number|null>(null);
 const sequence=useRef(0),lock=useRef(false);
 async function select(file:File|undefined){
  const token=++sequence.current;setPreview(null);setRaw("");setConfirmed(false);setCreated(null);setMessage("");
  if(!file)return;
  try{if(file.size>17*1024*1024)throw Error("El archivo supera 17 MiB.");const text=await file.text();const summary=inspect(JSON.parse(text));if(token!==sequence.current)return;setRaw(text);setPreview(summary)}
  catch(e){if(token===sequence.current)setMessage(e instanceof Error?e.message:"Archivo incompatible")}
 }
 async function submit(){
  if(lock.current||disabled||!preview||!confirmed||created!==null)return;
  lock.current=true;setBusy(true);setMessage("");
  try{
   const response=await fetch("/api/teacher/exam-drafts/import-package",{method:"POST",headers:{"Content-Type":"application/json"},body:raw,cache:"no-store"});
   const data=await response.json().catch(()=>null);
   if(!response.ok)throw Error(typeof data?.detail==="string"?data.detail:"Importación rechazada ("+response.status+"). Revise el formato y las dependencias.");
   if(!Number.isSafeInteger(data?.id)||data.id<=0||data.status!=="draft")throw Error("Respuesta inesperada. Consulte Mis borradores antes de repetir la importación.");
   setCreated(data.id);setRaw("");setMessage("Prueba importada como borrador. Revise las preguntas y los criterios antes de publicarla.");
  }catch(e){setMessage(e instanceof Error?e.message:"Error de importación. Consulte Mis borradores antes de reintentar.")}finally{setBusy(false);lock.current=false}
 }
 return <article className="exam-package-import"><h3>Importar prueba completa</h3><p>Seleccione un JSON de prueba completa. La comprobación inicial es orientativa; el servidor valida todo el contenido antes de guardarlo.</p><label>Archivo de prueba JSON<input type="file" accept=".json,application/json" disabled={busy||disabled} onChange={e=>void select(e.target.files?.[0])}/></label>
 {preview&&<><dl><dt>Título</dt><dd>{preview.title}</dd><dt>Código</dt><dd>{preview.code}</dd><dt>Materia</dt><dd>{preview.subject}</dd><dt>Preguntas</dt><dd>{preview.questions}</dd><dt>Unidades</dt><dd>{preview.units}</dd><dt>Rúbricas</dt><dd>{preview.rubrics}</dd><dt>Imágenes</dt><dd>{preview.images}</dd></dl>{created===null&&<><label className="role-option"><input type="checkbox" checked={confirmed} disabled={busy||disabled} onChange={e=>setConfirmed(e.target.checked)}/>Confirmo que puedo utilizar estos contenidos y que revisaré el borrador.</label><button type="button" disabled={busy||disabled||!confirmed} onClick={()=>void submit()}>{busy?"Importando…":"Importar como borrador"}</button></>}</>}
 <p role="status">{message}</p>{created!==null&&<button type="button" disabled={disabled} onClick={()=>onImported(created)}>Abrir borrador importado</button>}</article>
}
