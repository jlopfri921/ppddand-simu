import {useEffect,useRef,useState} from "react";
export type ListeningPolicy={mode:"individual"|"collective";repetitions:number;reading_seconds:number;pause_seconds:number;media_ids?:number[]};
type Item={media_id:number;used:number;remaining:number;wait_seconds:number};
function Player({policy,prefix}:{policy:ListeningPolicy;prefix:string}){
 const [items,setItems]=useState<Item[]>([]),[busy,setBusy]=useState(false),[message,setMessage]=useState(""),[playing,setPlaying]=useState(false);
 const audio=useRef<HTMLAudioElement>(null),url=useRef<string|null>(null),mounted=useRef(true);
 async function refresh(){const r=await fetch(prefix+"status",{cache:"no-store"});if(!r.ok)throw Error("No se pudo consultar el estado de escucha");const d=await r.json();if(mounted.current)setItems(d.items)}
 useEffect(()=>{mounted.current=true;void refresh().catch(e=>setMessage(e.message));const t=setInterval(()=>void refresh().catch(e=>{if(mounted.current)setMessage(e.message)}),2000);return()=>{mounted.current=false;clearInterval(t);if(url.current)URL.revokeObjectURL(url.current)}},[prefix]);
 async function play(id:number){setBusy(true);setMessage("");try{const r=await fetch(prefix+id+"/content",{method:"POST",cache:"no-store"});if(!r.ok){const d=await r.json();throw Error(d.detail??"Escucha no disponible")}const blob=await r.blob();if(!mounted.current)return;if(url.current)URL.revokeObjectURL(url.current);url.current=URL.createObjectURL(blob);if(!audio.current)throw Error("Reproductor no disponible");audio.current.src=url.current;setPlaying(true);await audio.current.play()}catch(e){if(mounted.current){setPlaying(false);setMessage(e instanceof Error?e.message:"Error de audio. Avise al aplicador.")}}finally{if(mounted.current){setBusy(false);void refresh().catch(()=>{})}}}
 return <section><p role="status">{message}</p><audio ref={audio} onEnded={()=>{setPlaying(false);if(url.current){URL.revokeObjectURL(url.current);url.current=null}audio.current?.removeAttribute("src")}} onError={()=>{setPlaying(false);setMessage("Error de reproducción. Avise al aplicador.")}}/>
 {items.map((item,i)=><div key={item.media_id}><p>Audio {i+1} · {item.remaining} de {policy.repetitions} escuchas disponibles</p><button disabled={busy||playing||item.remaining===0||item.wait_seconds>0} onClick={()=>void play(item.media_id)}>{item.remaining===0?"Escuchas agotadas":item.wait_seconds>0?"Esperar "+item.wait_seconds+" s":"Reproducir audio"}</button></div>)}{playing&&<p role="status">Reproducción en curso</p>}</section>
}
export default function Listening({policy,prefix,teacher=false}:{policy:ListeningPolicy;prefix:string;teacher?:boolean}){
 if(policy.mode==="collective"&&!teacher)return <section><h3>Comprensión auditiva</h3><p>Escucha el audio que reproducirá el profesor. Reproducciones previstas: {policy.repetitions}.</p></section>;
 if(policy.mode==="individual"&&teacher)return <p>Escucha individual en los dispositivos del alumnado.</p>;
 return <section><h3>{teacher?"Reproducción colectiva del aula":"Comprensión auditiva individual"}</h3><p>Lectura previa: {policy.reading_seconds} s. Pausa: {policy.pause_seconds} s.</p><Player policy={policy} prefix={prefix}/></section>
}
