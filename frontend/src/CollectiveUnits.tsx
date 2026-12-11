import {useEffect,useState} from "react";
import Listening,{type ListeningPolicy} from "./Listening";
export type ListeningUnit={id:string;title:string;listening:ListeningPolicy};
export default function CollectiveUnits({cid,units}:{cid:number;units:ListeningUnit[]}){
 const [selected,setSelected]=useState("");
 const collective=units.filter(u=>u.listening.mode==="collective");
 const active=collective.find(u=>u.id===selected)??collective[0];
 useEffect(()=>{setSelected("")},[cid]);
 return <section><h3>Comprensión auditiva por unidad</h3><ul>{units.map(u=><li key={u.id}>{u.title} · {u.listening.mode==="collective"?"Colectiva":"Individual"} · {u.listening.repetitions} escuchas por audio</li>)}</ul>{active?<><label>Unidad de reproducción<select value={active.id} onChange={e=>{if(window.confirm("Cambiar de unidad detiene el reproductor actual. Las escuchas consumidas no se restituyen automáticamente. ¿Continuar?"))setSelected(e.target.value)}}>{collective.map(u=><option key={u.id} value={u.id}>{u.title}</option>)}</select></label><Listening key={cid+"-"+active.id} teacher policy={active.listening} prefix={"/api/teacher/convocations/"+cid+"/units/"+active.id+"/listening/"}/></>:<p>Las unidades de escucha se realizan en los dispositivos del alumnado.</p>}</section>
}
