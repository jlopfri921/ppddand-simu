import {useState,useEffect} from "react";
import QuestionPreview,{type PreviewQuestion} from "./QuestionPreview";
import {VisualView,type VisualStimulus} from "./UnitResources";
import type {ListeningPolicy} from "./Listening";
type Unit={id:string;title:string;stimulus:VisualStimulus;question_ids:string[];listening?:ListeningPolicy};
export type RehearsalModel={title:string;code:string;version:number;content:{units?:Unit[];stimulus:VisualStimulus;questions:(PreviewQuestion&{id:string;unit_id?:string;stimulus_text?:string})[];evaluation?:{duration_minutes:number;mode:string};listening?:ListeningPolicy}};
function AudioSample({policy}:{policy:ListeningPolicy}){
 return <details><summary>Comprobar audios de la prueba</summary><p>{policy.mode==="collective"?"Escucha colectiva":"Escucha individual"} · {policy.repetitions} escuchas · Lectura {policy.reading_seconds} s · Pausa {policy.pause_seconds} s</p><p>Muestras docentes: no consumen reproducciones reales.</p>{policy.media_ids?.map((id,i)=><div key={id}><p>Audio {i+1}</p><audio controls preload="none" src={"/api/teacher/bank/media/"+id+"/content"}/></div>)}</details>
}
export default function ExamRehearsal({model}:{model:RehearsalModel}){
 const [index,setIndex]=useState(0),[review,setReview]=useState<string[]>([]),[finished,setFinished]=useState(false),[epoch,setEpoch]=useState(0),[solutions,setSolutions]=useState(false),[elapsed,setElapsed]=useState(0),[running,setRunning]=useState(false);
 const qs=model.content.questions,seconds=(model.content.evaluation?.duration_minutes??60)*60;
 useEffect(()=>{if(!running||finished)return;const t=window.setInterval(()=>setElapsed(n=>Math.min(seconds,n+1)),1000);return()=>window.clearInterval(t)},[running,finished,seconds]);
 const remaining=Math.max(0,seconds-elapsed);
 function reset(){setIndex(0);setReview([]);setFinished(false);setEpoch(n=>n+1);setSolutions(false);setElapsed(0);setRunning(false)}
 return <section><h3>{model.title} · v{model.version}</h3><p role="status">Ensayo docente local. No crea convocatoria, no guarda respuestas en el servidor y no consume escuchas.</p><p>Duración prevista: {seconds/60} min · {model.content.evaluation?.mode==="training"?"Entrenamiento libre":"Simulación fiel"}</p><p>Reloj orientativo: {Math.floor(remaining/60)}:{String(remaining%60).padStart(2,"0")} {remaining===0?"· Tiempo agotado (demostración)":""}</p><button type="button" disabled={finished||remaining===0} onClick={()=>setRunning(v=>!v)}>{running?"Pausar reloj":"Iniciar reloj"}</button><button type="button" onClick={()=>{if(window.confirm("¿Reiniciar el ensayo y borrar las respuestas de demostración?"))reset()}}>Reiniciar ensayo</button>
 <details><summary>Instrucciones generales</summary><p style={{whiteSpace:"pre-wrap"}}>{model.content.stimulus.text}</p><VisualView stimulus={model.content.stimulus}/>{model.content.listening&&<AudioSample policy={model.content.listening}/>}</details>
 <label><input type="checkbox" checked={solutions} onChange={e=>setSolutions(e.target.checked)}/>Mostrar soluciones docentes</label>
 {finished?<p role="status">Ensayo finalizado. No se ha registrado ninguna entrega real.</p>:<><nav aria-label="Navegación de preguntas" style={{display:"flex",flexWrap:"wrap",gap:"0.4rem"}}>{qs.map((q,i)=><button type="button" key={q.id} aria-current={index===i?"step":undefined} onClick={()=>setIndex(i)}>{i+1}{review.includes(q.id)?" ⚑":""}</button>)}</nav><p>Pregunta {index+1} de {qs.length}</p></>}
 <div key={epoch} hidden={finished}>{qs.map((q,i)=>{const u=model.content.units?.find(u=>u.id===q.unit_id);return <div key={q.id} hidden={i!==index}>{i===index&&u&&<><h4>{u.title}</h4><p style={{whiteSpace:"pre-wrap"}}>{u.stimulus.text}</p><VisualView stimulus={u.stimulus}/>{u.listening&&<AudioSample policy={u.listening}/>}</>}{q.stimulus_text&&<p>{q.stimulus_text}</p>}<QuestionPreview q={q} solutions={solutions}/></div>})}</div>
 {!finished&&qs.length>0&&<><label><input type="checkbox" checked={review.includes(qs[index].id)} onChange={e=>setReview(old=>e.target.checked?[...old,qs[index].id]:old.filter(id=>id!==qs[index].id))}/>Marcar para revisar</label><p>{review.length} preguntas marcadas</p><button type="button" disabled={index===0} onClick={()=>setIndex(i=>i-1)}>Anterior</button><button type="button" disabled={index>=qs.length-1} onClick={()=>setIndex(i=>i+1)}>Siguiente</button><button type="button" onClick={()=>{if(window.confirm("¿Finalizar el ensayo?")){setFinished(true);setRunning(false)}}}>Finalizar ensayo</button></>}
 </section>
}
