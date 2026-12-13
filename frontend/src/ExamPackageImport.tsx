import {useState,useRef} from "react";
import {examTemplates} from "./examTemplates";
type Preview={title:string;code:string;subject:string;questions:number;units:number;rubrics:number;images:number;audio:number};
function inspect(value:unknown):Preview{
 if(!value||typeof value!=="object")throw Error("El archivo debe contener un objeto JSON.");
 const p=value as Record<string,any>,b=p.package;
 if(p.schema_version!==1||typeof p.title!=="string"||typeof p.code!=="string"||!b||![2,3].includes(b.schema_version)||typeof b.subject_code!=="string"||b.rights_confirmed!==true||!Array.isArray(b.questions)||!Array.isArray(p.units))throw Error("Formato de prueba completa incompatible.");
 if(b.questions.length<1||b.questions.length>100||p.units.length<1||p.units.length>20)throw Error("Se requieren entre 1 y 100 preguntas y entre 1 y 20 unidades.");
 return {title:p.title,code:p.code,subject:b.subject_code,questions:b.questions.length,units:p.units.length,rubrics:Object.keys(b.rubrics??{}).length+p.units.reduce((n:number,u:any)=>n+(Array.isArray(u?.grouped_rubrics)?u.grouped_rubrics.length:0),0),images:Object.keys(b.images??{}).length,audio:Array.isArray(p.audio)?p.audio.length:0};
}
export default function ExamPackageImport({onImported,disabled=false}:{onImported:(id:number)=>void;disabled?:boolean}){
 const [preview,setPreview]=useState<Preview|null>(null),[raw,setRaw]=useState(""),[zip,setZip]=useState<File|null>(null),[confirmed,setConfirmed]=useState(false),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[created,setCreated]=useState<number|null>(null);
 const [template,setTemplate]=useState<keyof typeof examTemplates>("mat");
 function downloadTemplate(){const value=examTemplates[template];const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)+"\n"],{type:"application/json"}));const link=document.createElement("a");link.href=url;link.download="plantilla-"+template+".json";document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)}
 const sequence=useRef(0),lock=useRef(false);
 async function select(file:File|undefined){
  const token=++sequence.current;setPreview(null);setRaw("");setZip(null);setConfirmed(false);setCreated(null);setMessage("");
  if(!file)return;
  try{if(file.name.toLowerCase().endsWith(".zip")){if(file.size>12*1024*1024)throw Error("El ZIP supera 12 MiB.");setZip(file);return;}if(!file.name.toLowerCase().endsWith(".json"))throw Error("Seleccione JSON o ZIP.");if(file.size>17*1024*1024)throw Error("El archivo supera 17 MiB.");const text=await file.text();const summary=inspect(JSON.parse(text));if(token!==sequence.current)return;setRaw(text);setPreview(summary)}
  catch(e){if(token===sequence.current)setMessage(e instanceof Error?e.message:"Archivo incompatible")}
 }
 async function submit(){
  if(lock.current||disabled||(!preview&&!zip)||!confirmed||created!==null)return;
  lock.current=true;setBusy(true);setMessage("");
  try{
   const response=await fetch("/api/teacher/exam-drafts/"+(zip?"import-zip":"import-package"),{method:"POST",headers:{"Content-Type":zip?"application/zip":"application/json"},body:zip??raw,cache:"no-store"});
   const data=await response.json().catch(()=>null);
   if(!response.ok)throw Error(typeof data?.detail==="string"?data.detail:"Importación rechazada ("+response.status+"). Revise el formato y las dependencias.");
   if(!Number.isSafeInteger(data?.id)||data.id<=0||data.status!=="draft")throw Error("Respuesta inesperada. Consulte Mis borradores antes de repetir la importación.");
   setCreated(data.id);setRaw("");setMessage("Prueba importada como borrador. Revise las preguntas y los criterios antes de publicarla.");
  }catch(e){setMessage(e instanceof Error?e.message:"Error de importación. Consulte Mis borradores antes de reintentar.")}finally{setBusy(false);lock.current=false}
 }
 return <article className="exam-package-import"><h3>Importar prueba completa</h3><p>Seleccione un JSON o ZIP de prueba completa. La comprobación inicial es orientativa; el servidor valida todo el contenido antes de guardarlo.</p><details><summary>Descargar plantilla de ejemplo</summary><p>Ejemplos originales de dos preguntas. Adapte el código de materia al catálogo del centro y revise el contenido antes de importarlo.</p><label>Materia de la plantilla<select aria-label="Materia de la plantilla" value={template} onChange={e=>setTemplate(e.target.value as keyof typeof examTemplates)}><option value="len">Lengua Castellana</option><option value="mat">Matemáticas</option><option value="eng">Inglés</option><option value="fra">Francés</option></select></label><button type="button" onClick={downloadTemplate}>Descargar JSON de ejemplo</button></details><label>Archivo de prueba JSON o ZIP<input type="file" accept=".json,.zip,application/json,application/zip" disabled={busy||disabled} onChange={e=>void select(e.target.files?.[0])}/></label>
 {preview&&<><dl><dt>Título</dt><dd>{preview.title}</dd><dt>Código</dt><dd>{preview.code}</dd><dt>Materia</dt><dd>{preview.subject}</dd><dt>Preguntas</dt><dd>{preview.questions}</dd><dt>Unidades</dt><dd>{preview.units}</dd><dt>Rúbricas</dt><dd>{preview.rubrics}</dd><dt>Imágenes</dt><dd>{preview.images}</dd><dt>Audios</dt><dd>{preview.audio}</dd></dl></>}{zip&&<p>{zip.name} · {(zip.size/1024).toFixed(1)} KiB. El contenido interno se comprobará en el servidor.</p>}{(preview||zip)&&created===null&&<><label className="role-option"><input type="checkbox" checked={confirmed} disabled={busy||disabled} onChange={e=>setConfirmed(e.target.checked)}/>Confirmo que puedo utilizar estos contenidos y que revisaré el borrador.</label><button type="button" disabled={busy||disabled||!confirmed} onClick={()=>void submit()}>{busy?"Importando…":"Importar como borrador"}</button></>}
 <p role="status">{message}</p>{created!==null&&<button type="button" disabled={disabled} onClick={()=>onImported(created)}>Abrir borrador importado</button>}</article>
}
