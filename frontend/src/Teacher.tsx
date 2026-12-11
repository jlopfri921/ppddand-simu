import {useEffect,useState} from "react";
import Convocations from "./Convocations";
import Rubrics from "./Rubrics";
import OpenModel from "./OpenModel";
import CompositeBuilder from "./CompositeBuilder";
import QuestionBank from "./QuestionBank";
import Stimuli from "./Stimuli";
import Campaigns from "./Campaigns";
import MediaLibrary from "./MediaLibrary";
import CorrectionDashboard from "./Correction";
import {ApplicatorDashboard} from "./Preparation";
type User={id:number;idea_id:string;roles:string[]};
async function api(path:string,body?:unknown){
 const r=await fetch("/api/teacher/"+path,{method:body===undefined?"GET":"POST",headers:body===undefined?{}:{"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body),cache:"no-store"});
 const d=await r.json();if(!r.ok)throw Error(typeof d.detail==="string"?d.detail:"Operación no disponible");return d;
}
export default function Teacher(){
 const [user,setUser]=useState<User|null>(null),[activation,setActivation]=useState(false),[id,setId]=useState(""),[code,setCode]=useState(""),[password,setPassword]=useState(""),[message,setMessage]=useState(""),[busy,setBusy]=useState(false);
 const [builderOpen,setBuilderOpen]=useState(false);
 const [managerOpen,setManagerOpen]=useState(false);
 const [rubricsOpen,setRubricsOpen]=useState(false);
 const [modelOpen,setModelOpen]=useState(false);
 const [bankOpen,setBankOpen]=useState(false);
 const [stimuliOpen,setStimuliOpen]=useState(false);
 const [campaignOpen,setCampaignOpen]=useState(false);
 const [mediaOpen,setMediaOpen]=useState(false);
 const [correctorOpen,setCorrectorOpen]=useState(false);
 const [applicatorOpen,setApplicatorOpen]=useState(false);
 useEffect(()=>{api("me").then(setUser).catch(()=>{})},[]);
 async function act(fn:()=>Promise<void>){setBusy(true);setMessage("");try{await fn()}catch(e){setMessage(e instanceof Error?e.message:"Error")}finally{setBusy(false);setPassword("");setCode("")}}
 return <div className="admin"><h2>Acceso del profesorado</h2><p role="status">{message}</p>{user?<><p>Usuario: {user.idea_id}</p><button disabled={busy} onClick={()=>void act(async()=>{await api("logout",{});setUser(null);setManagerOpen(false);setBuilderOpen(false);setRubricsOpen(false);setModelOpen(false);setBankOpen(false);setStimuliOpen(false);setCampaignOpen(false);setMediaOpen(false);setApplicatorOpen(false);setCorrectorOpen(false)})}>Cerrar sesión</button>{managerOpen&&user.roles.includes("manager")?<><button onClick={()=>setManagerOpen(false)}>Volver al escritorio</button><button onClick={()=>{setBuilderOpen(false);setRubricsOpen(false);setModelOpen(false);setBankOpen(false);setStimuliOpen(false);setCampaignOpen(false);setMediaOpen(false)}}>Convocatorias</button> <button onClick={()=>{setBuilderOpen(false);setRubricsOpen(true);setModelOpen(false);setBankOpen(false);setStimuliOpen(false);setCampaignOpen(false);setMediaOpen(false)}}>Biblioteca de rúbricas</button> <button onClick={()=>{setBuilderOpen(false);setRubricsOpen(false);setModelOpen(true);setBankOpen(false);setStimuliOpen(false);setCampaignOpen(false);setMediaOpen(false)}}>Crear actividad escrita</button> <button onClick={()=>{setBuilderOpen(false);setRubricsOpen(false);setModelOpen(false);setBankOpen(true);setStimuliOpen(false);setCampaignOpen(false);setMediaOpen(false)}}>Banco de preguntas</button> <button onClick={()=>{setBuilderOpen(false);setRubricsOpen(false);setModelOpen(false);setBankOpen(false);setStimuliOpen(true);setCampaignOpen(false);setMediaOpen(false)}}>Biblioteca de estímulos</button> <button onClick={()=>{setBuilderOpen(false);setRubricsOpen(false);setModelOpen(false);setBankOpen(false);setStimuliOpen(false);setCampaignOpen(true);setMediaOpen(false)}}>Campañas de centro</button> <button onClick={()=>{setBuilderOpen(false);setRubricsOpen(false);setModelOpen(false);setBankOpen(false);setStimuliOpen(false);setCampaignOpen(false);setMediaOpen(true)}}>Biblioteca multimedia</button><button onClick={()=>{setBuilderOpen(true);setRubricsOpen(false);setModelOpen(false);setBankOpen(false);setStimuliOpen(false);setCampaignOpen(false);setMediaOpen(false)}}>Constructor de exámenes</button>{builderOpen?<CompositeBuilder/>:mediaOpen?<MediaLibrary/>:campaignOpen?<Campaigns/>:stimuliOpen?<Stimuli/>:bankOpen?<QuestionBank/>:rubricsOpen?<Rubrics/>:modelOpen?<OpenModel/>:<Convocations userId={user.id}/>}</>:applicatorOpen&&user.roles.includes("applicator")?<><button onClick={()=>setApplicatorOpen(false)}>Volver al escritorio</button><ApplicatorDashboard/></>:correctorOpen&&user.roles.includes("corrector")?<><button onClick={()=>setCorrectorOpen(false)}>Volver al escritorio</button><CorrectionDashboard/></>:<section>{[["manager","Gestor"],["applicator","Aplicador"],["corrector","Corrector"],["analysis","Análisis"],["results","Resultados y mejora"],["help","Formación y ayuda"]].filter(([r])=>r==="help"||user.roles.includes(r)||(user.roles.includes("leadership")&&["analysis","results"].includes(r))).map(([r,n])=><article key={r}><h3>{n}</h3><button disabled={busy} onClick={()=>void act(async()=>{const d=await api("spaces/"+r);if(r==="manager"){setManagerOpen(true)}else if(r==="applicator"){setApplicatorOpen(true)}else if(r==="corrector"){setCorrectorOpen(true)}else{setMessage(d.message)}})}>Consultar espacio</button></article>)}</section>}</>:<><button onClick={()=>{setActivation(!activation);setPassword("");setCode("")}}>{activation?"Volver a identificación":"Activar cuenta"}</button><form onSubmit={e=>{e.preventDefault();void act(async()=>{if(activation){await api("activate",{code,password});setActivation(false);setMessage("Cuenta activada. Identifíquese.")}else{await api("login",{idea_id:id,password});setUser(await api("me"))}})}}>{activation?<label>Código de activación<input required value={code} onChange={e=>setCode(e.target.value)}/></label>:<label>Identificador IdEA<input required autoComplete="username" value={id} onChange={e=>setId(e.target.value)}/></label>}<label>{activation?"Nueva contraseña propia":"Contraseña del simulador"}<input required type="password" minLength={activation?12:undefined} autoComplete={activation?"new-password":"current-password"} value={password} onChange={e=>setPassword(e.target.value)}/></label><p>No utilice su contraseña real de Séneca.</p><button disabled={busy}>{activation?"Activar":"Acceder"}</button></form></>}</div>
}
