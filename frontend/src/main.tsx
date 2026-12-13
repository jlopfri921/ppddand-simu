import React, {useEffect,useState} from "react";
import {createRoot} from "react-dom/client";
import "./style.css";
import Admin from "./Admin";
import Teacher from "./Teacher";
import ErrorBoundary from "./ErrorBoundary";
import {publicJson,parseIdentity,parseSpaces,type Space,type Identity} from "./publicApi";
function App(){
 const [admin,setAdmin]=useState(false);
 const [teacher,setTeacher]=useState(false);
 const [spaces,setSpaces]=useState<Space[]>([]);
 const [identity,setIdentity]=useState<Identity|null>(null);
 useEffect(()=>{const controller=new AbortController();publicJson("/api/public/identity",controller.signal).then(parseIdentity).then(d=>{if(!controller.signal.aborted)setIdentity(d)}).catch(()=>{});return()=>controller.abort()},[]);
 const [status,setStatus]=useState("Comprobando conexión…");
 const [dark,setDark]=useState(()=>{try{return localStorage.getItem("theme")==="dark"}catch{return false}});
 useEffect(()=>{document.documentElement.dataset.theme=dark?"dark":"light";try{localStorage.setItem("theme",dark?"dark":"light")}catch{/* Theme remains usable without storage. */}},[dark]);
 useEffect(()=>{const controller=new AbortController();Promise.all([publicJson("/api/health",controller.signal),publicJson("/api/spaces",controller.signal).then(parseSpaces)]).then(([h,s])=>{if(controller.signal.aborted)return;if(typeof h!=="object"||h===null||!("database" in h)||h.database!=="postgresql")throw Error("Servicio no disponible");setSpaces(s);setStatus("PostgreSQL conectado")}).catch(()=>{if(!controller.signal.aborted)setStatus("Servicio no disponible")});return()=>controller.abort()},[]);
 return <><a className="skip-link" href="#main-content">Saltar al contenido principal</a><header><strong>PPDDAND-SIMU</strong><button type="button" aria-pressed={dark} onClick={()=>setDark(!dark)}>{dark?"Modo claro":"Modo oscuro"}</button></header><main id="main-content" tabIndex={-1}><p className="tag">SIMULADOR EDUCATIVO · NO OFICIAL</p><p><strong>{identity?.center_name?.trim()||"Centro educativo"}</strong></p>{!teacher&&!admin&&<><p>No es una prueba oficial de la Junta de Andalucía.</p><h1>Simulador Pruebas de Diagnóstico Andalucía</h1><p>Capacitación digital, aplicación, corrección y análisis de resultados.</p></>}{(!teacher&&!admin||status==="Servicio no disponible")&&<p role="status">{status}</p>}{teacher?<><button onClick={()=>setTeacher(false)}>Volver al inicio</button><Teacher/></>:admin?<><button onClick={()=>setAdmin(false)}>Volver al inicio</button><Admin/></>:<section aria-label="Espacios previstos">{spaces.some(s=>s.id!=="student"&&s.id!=="admin")&&<article><h2>Profesorado</h2><p>Identifícate para acceder a tus perfiles de trabajo.</p><button onClick={()=>setTeacher(true)}>Acceso docente</button></article>}
{spaces.some(s=>s.id==="admin")&&<article><h2>Administración</h2><p>Configurar el centro, las cuentas y los permisos.</p><button onClick={()=>setAdmin(true)}>Abrir administración</button></article>}</section>}</main><footer>PPDDAND-SIMU · {identity?.version??"Versión no disponible"} · No introducir nombres ni identificadores personales del alumnado</footer></>
}
createRoot(document.getElementById("root")!).render(<ErrorBoundary><App/></ErrorBoundary>);
