import {useState,useRef} from "react";
import {examTemplates} from "./examTemplates";
import {gradeLabel} from "./educationGrades";
type Preview={title:string;code:string;subject:string;questions:number;units:number;rubrics:number;images:number;audio:number};
type ServerPreview=Preview&{status:"prevalidated";persisted:false;grade_code?:string|null;duration_minutes:number;mode:string;warnings:string[]};
function importError(status:number,detail:unknown,phase:"validation"|"import"){
 const guidance:Record<number,string>={
  400:"Compruebe que el archivo no esté dañado.",
  401:"La sesión ha caducado. Identifíquese de nuevo.",
  403:"Se requiere autorización de gestión de pruebas.",
  409:"Revise si el código ya existe o si la prueba se ha importado anteriormente.",
  413:"Reduzca el tamaño del archivo o divida los recursos.",
  415:"Utilice JSON, ZIP, XLSX o DOCX según la plantilla correspondiente.",
  422:"Revise la estructura, las claves, las referencias y las soluciones. Utilice una plantilla descargable.",
  429:"Se han realizado demasiadas solicitudes. Inténtelo más adelante."
 };
 const fallback=phase==="validation"?"Prevalidación rechazada":"Importación rechazada";
 const message=typeof detail==="string"&&detail.length<=600?detail:fallback+" ("+status+").";
 return message+" "+(guidance[status]??(status>=500?"No repita una importación sin consultar primero Mis borradores.":"Revise el archivo antes de continuar."));
}
function inspect(value:unknown):Preview{
 if(!value||typeof value!=="object")throw Error("El archivo debe contener un objeto JSON.");
 const p=value as Record<string,any>,b=p.package;
 if(p.schema_version!==1||typeof p.title!=="string"||typeof p.code!=="string"||!b||![2,3].includes(b.schema_version)||typeof b.subject_code!=="string"||b.rights_confirmed!==true||!Array.isArray(b.questions)||!Array.isArray(p.units))throw Error("Formato de prueba completa incompatible.");
 if(b.questions.length<1||b.questions.length>100||p.units.length<1||p.units.length>20)throw Error("Se requieren entre 1 y 100 preguntas y entre 1 y 20 unidades.");
 return {title:p.title,code:p.code,subject:b.subject_code,questions:b.questions.length,units:p.units.length,rubrics:Object.keys(b.rubrics??{}).length+p.units.reduce((n:number,u:any)=>n+(Array.isArray(u?.grouped_rubrics)?u.grouped_rubrics.length:0),0),images:Object.keys(b.images??{}).length,audio:Array.isArray(p.audio)?p.audio.length:0};
}
export default function ExamPackageImport({onImported,disabled=false,subjects=[]}:{onImported:(id:number)=>void;disabled?:boolean;subjects?:{id:number;name:string;code?:string}[]}){
 const [preview,setPreview]=useState<Preview|null>(null),[raw,setRaw]=useState(""),[binary,setBinary]=useState<File|null>(null),[confirmed,setConfirmed]=useState(false),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[created,setCreated]=useState<number|null>(null);
 const [validated,setValidated]=useState<ServerPreview|null>(null),[uncertain,setUncertain]=useState(false);
 const [excelSubject,setExcelSubject]=useState("");
 const [template,setTemplate]=useState<keyof typeof examTemplates>("mat");
 function downloadTemplate(){const value=examTemplates[template];const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)+"\n"],{type:"application/json"}));const link=document.createElement("a");link.href=url;link.download="plantilla-"+template+".json";document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000)}
 const sequence=useRef(0),lock=useRef(false);
 async function select(file:File|undefined){
  const token=++sequence.current;setPreview(null);setValidated(null);setUncertain(false);setRaw("");setBinary(null);setConfirmed(false);setCreated(null);setMessage("");
  if(!file)return;
  try{if(file.name.toLowerCase().endsWith(".docx")){if(file.size>2*1024*1024)throw Error("El Word supera 2 MiB.");setBinary(file);return;}if(file.name.toLowerCase().endsWith(".xlsx")){if(file.size>2*1024*1024)throw Error("El Excel supera 2 MiB.");setBinary(file);return;}if(file.name.toLowerCase().endsWith(".zip")){if(file.size>12*1024*1024)throw Error("El ZIP supera 12 MiB.");setBinary(file);return;}if(!file.name.toLowerCase().endsWith(".json"))throw Error("Seleccione JSON, ZIP, XLSX o DOCX.");if(file.size>17*1024*1024)throw Error("El archivo supera 17 MiB.");const text=await file.text();const summary=inspect(JSON.parse(text));if(token!==sequence.current)return;setRaw(text);setPreview(summary)}
  catch(e){if(token===sequence.current)setMessage(e instanceof Error?e.message:"Archivo incompatible")}
 }
 async function validate(){
  if(lock.current||disabled||(!raw&&!binary)||created!==null)return;
  lock.current=true;setBusy(true);setValidated(null);setConfirmed(false);setMessage("");
  const kind=binary?.name.toLowerCase().split(".").pop();
  const mime=kind==="docx"?"application/vnd.openxmlformats-officedocument.wordprocessingml.document":kind==="xlsx"?"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":kind==="zip"?"application/zip":"application/json";
  try{const response=await fetch("/api/teacher/exam-drafts/"+(binary?"validate-file/"+kind:"validate-package"),{method:"POST",headers:{"Content-Type":mime},body:binary??raw,cache:"no-store"});const data=await response.json().catch(()=>null);if(!response.ok)throw Error(importError(response.status,data?.detail,"validation"));if(data?.status!=="prevalidated"||data.persisted!==false)throw Error("Respuesta de prevalidación incompatible.");setValidated(data);setPreview(data);setMessage("Prevalidación superada. No se han creado registros. Revise el resumen antes de importar.")}catch(e){setMessage(e instanceof Error?e.message:"No se pudo prevalidar el archivo")}finally{setBusy(false);lock.current=false}
 }
 async function submit(){
  if(lock.current||disabled||!validated||(!raw&&!binary)||!confirmed||uncertain||created!==null)return;
  lock.current=true;setBusy(true);setMessage("");
  try{
   const xlsx=binary?.name.toLowerCase().endsWith(".xlsx"),docx=binary?.name.toLowerCase().endsWith(".docx");
   const response=await fetch("/api/teacher/exam-drafts/"+(docx?"import-docx":xlsx?"import-xlsx":binary?"import-zip":"import-package"),{method:"POST",headers:{"Content-Type":docx?"application/vnd.openxmlformats-officedocument.wordprocessingml.document":xlsx?"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":binary?"application/zip":"application/json"},body:binary??raw,cache:"no-store"});
   const data=await response.json().catch(()=>null);
   if(!response.ok){if(response.status>=500)setUncertain(true);throw Error(importError(response.status,data?.detail,"import"))}
   if(!Number.isSafeInteger(data?.id)||data.id<=0||data.status!=="draft"){setUncertain(true);throw Error("Respuesta inesperada. Consulte Mis borradores antes de repetir la importación.")}
   setCreated(data.id);setRaw("");setMessage("Prueba importada como borrador. Revise las preguntas y los criterios antes de publicarla.");
  }catch(e){if(e instanceof TypeError)setUncertain(true);setMessage(e instanceof Error?e.message:"Error de importación. Consulte Mis borradores antes de reintentar.")}finally{setBusy(false);lock.current=false}
 }
 return <article className="exam-package-import"><h3>Importar prueba completa</h3><p>Seleccione un JSON, ZIP, Excel o Word de prueba completa. Prevalide el archivo en el servidor, revise el resumen y confirme la importación. La comprobación de composición definitiva se repite al guardar.</p><details><summary>Descargar plantilla de ejemplo</summary><p>Ejemplos originales de dos preguntas. Adapte el código de materia al catálogo del centro y revise el contenido antes de importarlo.</p><label>Materia de la plantilla<select aria-label="Materia de la plantilla" value={template} onChange={e=>setTemplate(e.target.value as keyof typeof examTemplates)}><option value="len">Lengua Castellana</option><option value="mat">Matemáticas</option><option value="eng">Inglés</option><option value="fra">Francés</option></select></label><button type="button" onClick={downloadTemplate}>Descargar JSON de ejemplo</button><hr/><label>Materia para Excel o Word<select aria-label="Materia para Excel" value={excelSubject} onChange={e=>setExcelSubject(e.target.value)}><option value="">Seleccione materia activa</option>{subjects.filter(s=>s.code).map(s=><option key={s.id} value={s.code}>{s.name}</option>)}</select></label><button type="button" disabled={!excelSubject||disabled||busy} onClick={()=>{const a=document.createElement("a");a.href="/api/teacher/exam-drafts/xlsx-template?subject_code="+encodeURIComponent(excelSubject);a.download="plantilla-prueba.xlsx";document.body.appendChild(a);a.click();a.remove()}}>Descargar plantilla Excel</button><button type="button" disabled={!excelSubject||disabled||busy} onClick={()=>{const a=document.createElement("a");a.href="/api/teacher/exam-drafts/docx-template?subject_code="+encodeURIComponent(excelSubject);a.download="plantilla-prueba.docx";document.body.appendChild(a);a.click();a.remove()}}>Descargar plantilla Word</button></details><label>Archivo de prueba JSON, ZIP, XLSX o DOCX<input type="file" accept=".json,.zip,.xlsx,.docx,application/vnd.openxmlformats-officedocument.wordprocessingml.document,application/json,application/zip,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" disabled={busy||disabled} onChange={e=>void select(e.target.files?.[0])}/></label>
 {preview&&<><p><strong>{validated?"Resumen validado por el servidor":"Resumen local orientativo"}</strong></p><dl><dt>Título</dt><dd>{preview.title}</dd><dt>Código</dt><dd>{preview.code}</dd><dt>Materia</dt><dd>{preview.subject}</dd><dt>Preguntas</dt><dd>{preview.questions}</dd><dt>Unidades</dt><dd>{preview.units}</dd><dt>Rúbricas</dt><dd>{preview.rubrics}</dd><dt>Imágenes</dt><dd>{preview.images}</dd><dt>Audios</dt><dd>{preview.audio}</dd>{validated&&<><dt>Nivel educativo</dt><dd>{gradeLabel(validated.grade_code)}</dd><dt>Duración</dt><dd>{validated.duration_minutes} minutos</dd><dt>Modalidad</dt><dd>{validated.mode==="faithful"?"Fiel":"Entrenamiento"}</dd></>}</dl></>}{binary&&<p>{binary.name} · {(binary.size/1024).toFixed(1)} KiB. El contenido interno se comprueba mediante la prevalidación.</p>}{(raw||binary)&&created===null&&<button type="button" disabled={busy||disabled||uncertain} onClick={()=>void validate()}>{busy?"Procesando…":"Prevalidar archivo"}</button>}{validated&&created===null&&<><p>Prevalidación sin persistencia. Revise las advertencias:</p><ul>{validated.warnings.map((w,i)=><li key={i}>{w}</li>)}</ul><label className="role-option"><input type="checkbox" checked={confirmed} disabled={busy||disabled} onChange={e=>setConfirmed(e.target.checked)}/>Confirmo que puedo utilizar estos contenidos y que revisaré el borrador.</label><button type="button" disabled={busy||disabled||!confirmed||uncertain} onClick={()=>void submit()}>{busy?"Importando…":"Importar como borrador"}</button></>}
 {uncertain&&<p role="alert">Resultado de importación incierto. Consulte Mis borradores antes de seleccionar o importar de nuevo el archivo.</p>}<p role="status" style={{whiteSpace:"pre-wrap",overflowWrap:"anywhere"}}>{message}</p>{created!==null&&<button type="button" disabled={disabled} onClick={()=>onImported(created)}>Abrir borrador importado</button>}</article>
}
