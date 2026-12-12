import {useEffect,useState} from "react";
import {createRoot} from "react-dom/client";
import Student from "./Student";
import ErrorBoundary from "./ErrorBoundary";
import {publicJson,parseIdentity} from "./publicApi";
import "./style.css";
function StudentPortal(){
 const [center,setCenter]=useState<string|null>(null);
 useEffect(()=>{const controller=new AbortController();publicJson("/api/public/identity",controller.signal).then(parseIdentity).then(d=>{if(!controller.signal.aborted)setCenter(d.center_name)}).catch(()=>{});return()=>controller.abort()},[]);
 return <><a className="skip-link" href="#main-content">Saltar al contenido principal</a><main id="main-content" tabIndex={-1}><Student centerName={center}/></main><footer>Simulador educativo · No es una prueba oficial de la Junta de Andalucía.</footer></>;
}
createRoot(document.getElementById("root")!).render(<ErrorBoundary><StudentPortal/></ErrorBoundary>);
