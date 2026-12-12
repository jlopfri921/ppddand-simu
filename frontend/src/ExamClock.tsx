import {useEffect,useRef,useState} from "react";
export function useExamClock(deadline:string|null,serverNow:string|null,closed=false){
 const anchor=useRef({remaining:0,mono:0});
 const [seconds,setSeconds]=useState(0);
 useEffect(()=>{
  if(!deadline||!serverNow||closed){setSeconds(0);return}
  anchor.current={remaining:Math.max(0,Date.parse(deadline)-Date.parse(serverNow)),mono:performance.now()};
  const tick=()=>setSeconds(Math.max(0,Math.ceil((anchor.current.remaining-performance.now()+anchor.current.mono)/1000)));
  tick();const id=window.setInterval(tick,250);return()=>window.clearInterval(id)
 },[deadline,serverNow,closed]);
 return seconds
}
export default function ExamClock({seconds,duration,showTimer=true,showProgress=true,warnings=[10,5,1],large=false,closed=false}:{seconds:number;duration:number;showTimer?:boolean;showProgress?:boolean;warnings?:number[];large?:boolean;closed?:boolean}){
 const threshold=[...warnings].sort((a,b)=>a-b).find(m=>seconds<=m*60);
 const urgent=seconds>0&&threshold!==undefined;
 const time=String(Math.floor(seconds/60)).padStart(2,"0")+":"+String(seconds%60).padStart(2,"0");
 return <section aria-label="Tiempo de la prueba" style={{padding:large?"2rem":"0.75rem",textAlign:large?"center":"left",border:"1px solid currentColor",borderRadius:8}}>
 {showTimer&&<><span>Tiempo restante</span><div role="timer" aria-label="Tiempo restante en minutos y segundos" style={{fontVariantNumeric:"tabular-nums",fontSize:large?"clamp(3rem,15vw,12rem)":"1.75rem",fontWeight:700}}>{time}</div></>}
 {showProgress&&<progress aria-label="Proporción de tiempo restante" max={Math.max(1,duration*60)} value={Math.min(seconds,duration*60)} style={{width:"100%"}}/>}
 <p role="status" aria-live="polite">{closed?"Prueba cerrada":seconds===0?"Tiempo agotado":urgent?"Quedan "+threshold+" minutos o menos":""}</p>
 </section>
}
