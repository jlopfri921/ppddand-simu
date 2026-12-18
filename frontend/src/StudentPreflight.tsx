import {useEffect,useRef,useState} from "react"

type Connection="idle"|"checking"|"ok"|"failed"
type Sound="idle"|"playing"|"played"|"failed"

export default function StudentPreflight({standalone=false,center}:{standalone?:boolean;center?:string|null}){
 const [connection,connect]=useState<Connection>("idle")
 const [text,write]=useState(""),[visible,canRead]=useState(false)
 const [sound,setSound]=useState<Sound>("idle"),[heard,confirmSound]=useState(false)
 const [help,ask]=useState(false)
 const audio=useRef<AudioContext|null>(null)
 const request=useRef<AbortController|null>(null)
 const keyboard=text.trim().toUpperCase()==="PRUEBA"
 const passed=[connection==="ok",keyboard,visible,heard].filter(Boolean).length
 const blocked=help||connection==="failed"||sound==="failed"
 const status=blocked?"Necesito ayuda":passed===4?"Puesto listo":"Comprobando el equipo"

 async function checkConnection(){
  request.current?.abort()
  const controller=new AbortController()
  request.current=controller
  connect("checking")
  const timeout=window.setTimeout(()=>controller.abort(),5000)
  try{
   const response=await fetch("/api/health",{cache:"no-store",credentials:"omit",signal:controller.signal})
   if(!response.ok||(await response.json()).database!=="postgresql")throw Error()
   if(request.current===controller)connect("ok")
  }catch{if(request.current===controller)connect("failed")}
  finally{clearTimeout(timeout)}
 }

 function stopAudio(){
  const ctx=audio.current
  audio.current=null
  if(ctx)void ctx.close().catch(()=>{})
 }
 async function play(){
  stopAudio()
  confirmSound(false)
  setSound("playing")
  try{
   const ctx=new AudioContext()
   audio.current=ctx
   const timeout=window.setTimeout(()=>{
    if(audio.current===ctx){stopAudio();setSound("failed")}
   },5000)
   await ctx.resume()
   if(audio.current!==ctx)return
   const start=ctx.currentTime+0.04
   for(const [i,tone] of [440,660].entries()){
    const osc=ctx.createOscillator(),gain=ctx.createGain(),t=start+i*.53
    osc.frequency.value=tone
    gain.gain.setValueAtTime(0,t)
    gain.gain.linearRampToValueAtTime(.055,t+.025)
    gain.gain.linearRampToValueAtTime(0,t+.38)
    osc.connect(gain);gain.connect(ctx.destination)
    if(i===1)osc.onended=()=>{
     clearTimeout(timeout)
     if(audio.current===ctx){stopAudio();setSound("played")}
    }
    osc.start(t);osc.stop(t+.40)
   }
  }catch{stopAudio();setSound("failed")}
 }
 useEffect(()=>{
  if(standalone)void checkConnection()
  function offline(){request.current?.abort();connect("failed")}
  window.addEventListener("offline",offline)
  return ()=>{
   window.removeEventListener("offline",offline)
   request.current?.abort();request.current=null;stopAudio()
  }
 },[standalone])
 const content=<>
  <div className="check-result" data-state={blocked?"help":passed===4?"ready":"checking"} role="status">
   <strong>{status}</strong><span>{passed} de 4 comprobaciones</span>
  </div>
  <div className="check-grid">
   <div><h3>1 · Conexión</h3>
    <p role="status">{{idle:"Comprueba el acceso al servidor.",checking:"Comprobando…",ok:"Servidor accesible",failed:"Sin conexión. Revisa la red y vuelve a intentarlo."}[connection]}</p>
    <button type="button" disabled={connection==="checking"} onClick={()=>void checkConnection()}>Comprobar conexión</button>
   </div>
   <div><h3>2 · Teclado</h3>
    <label>Escribe PRUEBA<input value={text} maxLength={12} autoComplete="off" spellCheck={false} onChange={e=>write(e.target.value)}/></label>
    <p role="status">{keyboard?"Teclado comprobado":"Usa solo la palabra de ejemplo."}</p>
   </div>
   <div><h3>3 · Pantalla</h3>
    <p>Lee estos caracteres y comprueba que distingues los símbolos.</p>
    <div className="check-sample">Á ñ 8 3 · ▲ ● ◆</div>
    <label className="role-option"><input type="checkbox" checked={visible} onChange={e=>canRead(e.target.checked)}/>Puedo leer el texto y utilizar los controles.</label>
   </div>
   <div><h3>4 · Sonido</h3>
    <p role="status">{{idle:"Ajusta el volumen a un nivel cómodo.",playing:"Escucha los dos tonos…",played:heard?"Sonido confirmado.":"Si falta algún tono, revisa el volumen y repite.",failed:"No se pudo reproducir el sonido. Vuelve a intentarlo."}[sound]}</p>
    <button type="button" disabled={sound==="playing"} onClick={()=>void play()}>Reproducir tono de prueba</button>
    <label className="role-option"><input type="checkbox" disabled={sound!=="played"} checked={heard} onChange={e=>confirmSound(e.target.checked)}/>He escuchado los dos tonos.</label>
   </div>
  </div>
  <div className="check-actions">
   <button type="button" aria-pressed={help} onClick={()=>ask(!help)}>{help?"Ya tengo ayuda":"Necesito ayuda"}</button>
   {standalone&&<a href="/">Ir al acceso de la prueba →</a>}
  </div>
  <p>{blocked?"Avisa al profesorado y deja esta pantalla a la vista. No se envía un aviso automático.":passed===4?"Espera a que el profesorado indique cuándo entrar.":"El resultado se muestra solo en esta pantalla."}</p>
  <small>Los tonos se generan en este equipo y no consumen escuchas. Si el sonido es colectivo, el profesorado debe comprobar los altavoces del aula. Una prueba ya iniciada sigue contando el tiempo.</small>
 </>
 if(standalone)return <div className="student-preflight station-check">
  <small>{center||"Simulador educativo"} · Antes de empezar</small>
  <h1>Comprobación del puesto</h1>
  <p>No necesitas tu tarjeta. Esta pantalla no abre el examen.</p>
  {content}
 </div>
 return <details className="student-preflight">
  <summary>Comprobación técnica previa (opcional)</summary>
  <p>Comprueba el equipo sin iniciar el examen. No introduzcas datos personales.</p>
  {content}
 </details>
}
