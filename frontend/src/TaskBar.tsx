import {useEffect,useState} from "react"
import {request} from "./Workbench"

import {needsReview,type TaskSession} from "./taskFilters"
export type Shortcut="full"|"draft"|"open"|"active"|"pending"
type Props={owner:number;roles:string[];busy:boolean;open:(role:string,task?:Shortcut)=>void}

export function TaskBar({owner,roles,busy,open}:Props){
 type Upcoming=TaskSession & {scheduled_at?:string,group_name?:string,subject_name?:string,title?:string}
 const [agenda,setAgenda]=useState<Record<string,Upcoming[]>>({})
 const [counts,setCounts]=useState<Partial<Record<Shortcut,number>>>({})
 const [failed,fail]=useState(false)
 useEffect(()=>{
  let alive=true
  function read(role:string,path:string,count:(rows:TaskSession[])=>Partial<Record<Shortcut,number>>){
   if(!roles.includes(role))return
   request(path).then(d=>{
    if(!alive)return
    if(role!=="corrector")setAgenda(old=>({...old,[role]:d.convocations.filter((c:Upcoming)=>(role==="applicator"||c.created_by===owner)&&c.status==="draft"&&Date.parse(c.scheduled_at??"")>=Date.now())}))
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
 const next=Object.entries(agenda).flatMap(([role,rows])=>rows.map(c=>({role,c}))).sort((a,b)=>Date.parse(a.c.scheduled_at!)-Date.parse(b.c.scheduled_at!))[0]
 return <><div className="task-bar" role="group" aria-label="Accesos a mis tareas">
  <div><strong>Mis tareas</strong><small>Todos los cursos</small></div>
  {roles.includes("manager")&&<button disabled={busy} onClick={()=>open("manager","full")}>+ Simulacro completo</button>}
  {link("manager","draft","Por preparar")}
  {link("manager","open","En curso")}
  {link("applicator","active","Aplicar o supervisar")}
  {link("corrector","pending","Por corregir")}
  {failed&&<small role="status">Faltan recuentos. Abre el perfil para consultar las tareas.</small>}
 </div>
 {next&&<div className="daily-next"><strong>Próxima prueba</strong><span>{new Date(next.c.scheduled_at!).toLocaleString("es-ES",{dateStyle:"medium",timeStyle:"short"})} · {next.c.group_name} · {next.c.subject_name||next.c.title}</span><button disabled={busy} onClick={()=>open(next.role,next.role==="manager"?"draft":"active")}>Ver programación</button></div>}</>
}
