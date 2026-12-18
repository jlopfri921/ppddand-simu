import {useEffect,useState} from "react";
import {createRoot} from "react-dom/client";
import StudentPreflight from "./StudentPreflight";
import Student from "./Student";
import ErrorBoundary from "./ErrorBoundary";
import {publicJson,parseIdentity} from "./publicApi";
import "./style.css";
function StudentPortal(){
 const [center,setCenter]=useState<string|null>(null);
 const [version,setVersion]=useState<string|null>(null);
 const [dark,setDark]=useState(()=>{try{return localStorage.getItem("theme")==="dark"}catch{return false}});
 useEffect(()=>{document.documentElement.dataset.theme=dark?"dark":"light";try{localStorage.setItem("theme",dark?"dark":"light")}catch{}},[dark]);
 useEffect(()=>{const controller=new AbortController();publicJson("/api/public/identity",controller.signal).then(parseIdentity).then(d=>{if(!controller.signal.aborted){setCenter(d.center_name);setVersion(d.version)}}).catch(()=>{});return()=>controller.abort()},[]);
 return <><a className="skip-link" href="#main-content">Saltar al contenido principal</a><header><strong>Acceso a la prueba</strong><button type="button" aria-pressed={dark} onClick={()=>setDark(!dark)}>{dark?"Modo claro":"Modo oscuro"}</button></header><main id="main-content" tabIndex={-1}>{new URLSearchParams(location.search).get("comprobar")==="1"?<StudentPreflight standalone center={center}/>:<Student centerName={center}/>}</main><footer>Simulador educativo · No es una prueba oficial de la Junta de Andalucía.{version&&<> · {version}</>}</footer></>;
}
createRoot(document.getElementById("root")!).render(<ErrorBoundary><StudentPortal/></ErrorBoundary>);
