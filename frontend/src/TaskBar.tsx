import {useEffect,useState} from "react"
import {request} from "./Workbench"

import {needsReview,type TaskSession} from "./taskFilters"
export type Shortcut="full"|"draft"|"open"|"active"|"pending"
type Props={owner:number;roles:string[];busy:boolean;open:(role:string,task?:Shortcut)=>void}

export function TaskBar({owner,roles,busy,open}:Props){
 const [counts,setCounts]=useState<Partial<Record<Shortcut,number>>>({})
 const [failed,fail]=useState(false)
 useEffect(()=>{
  let alive=true
  function read(role:string,path:string,count:(rows:TaskSession[])=>Partial<Record<Shortcut,number>>){
   if(!roles.includes(role))return
   request(path).then(d=>{
    if(!alive)return
    const values=count(d.convocations)
    setCounts(old=>({...old,...values}))
   }).catch(()=>{if(alive)fail(true)})
  }
  read("manager","convocations",rows=>({
   draft:rows.filter(c=>c.created_by===owner&&c.status==="draft").length,
   open:rows.filter(c=>c.created_by===owner&&c.status==="open").length
  }))
  read("applicator","convocations?assigned_only=true",rows=>({active:rows.filter(c=>["draft","open"].includes(c.status)).length}))
  read("corrector","correction/convocations",rows=>({pending:rows.filter(needsReview).length}))
  return ()=>{alive=false}
 },[roles,owner])
 if(!roles.some(r=>["manager","applicator","corrector"].includes(r)))return null
 function link(role:string,task:Shortcut,label:string){
  return roles.includes(role)&&<button disabled={busy} onClick={()=>open(role,task)}>{label} <strong>{counts[task]??"—"}</strong></button>
 }
 return <div className="task-bar" role="group" aria-label="Accesos a mis tareas">
  <div><strong>Mis tareas</strong><small>Todos los cursos</small></div>
  {roles.includes("manager")&&<button disabled={busy} onClick={()=>open("manager","full")}>+ Simulacro completo</button>}
  {link("manager","draft","Por preparar")}
  {link("manager","open","En curso")}
  {link("applicator","active","Aplicar o supervisar")}
  {link("corrector","pending","Por corregir")}
  {failed&&<small role="status">Faltan recuentos. Abre el perfil para consultar las tareas.</small>}
 </div>
}
