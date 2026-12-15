import {useEffect,useRef,useState} from "react"

const paths={
 home:"M3 10 12 3l9 7v11h-7v-7h-4v7H3z",
 design:"M5 3h10l4 4v14H5z M14 3v6h5 M9 13h6 M9 17h4",
 library:"M3 4h4v16H3z M10 4v16 M14 5l4-1 4 15-4 1z",
 calendar:"M3 6h18v15H3z M7 3v6 M17 3v6 M3 11h18 M8 15h2 M14 15h2",
 settings:"M3 7h6m4 0h8M3 17h11m4 0h3 M9 4h4v6H9z M14 14h4v6h-4z",
 guide:"M12 5v14M5 12h14",
 arrow:"M4 12h16m-6-6 6 6-6 6",
 down:"M6 9l6 6 6-6",
 analysis:"M4 20V9m8 11V4m8 16v-7",
 corrector:"M4 12l5 5L20 6",
}
export function Icon({name}:{name:keyof typeof paths}){
 return <svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={paths[name]}/></svg>
}

const groups=[
 ["Exámenes","design",[
  ["guide","Creación guiada"],["full","Simulacro completo"],["builder","Constructor de exámenes"],["assemble","Generar desde el banco"],
  ["model","Crear actividad escrita"],["import","Importar prueba completa"],["templates","Modelos de ejemplo"]
 ]],
 ["Bibliotecas","library",[
  ["bank","Banco de preguntas"],["rubrics","Biblioteca de rúbricas"],["stimuli","Biblioteca de estímulos"],
  ["media","Biblioteca multimedia"],["released","Recursos liberados"],["inventory","Inventario de contenidos"]
 ]],
 ["Aplicación","calendar",[["plan","Programar simulacro"],["convocations","Convocatorias"],["campaign","Campañas de centro"]]]
] as const
export type ManagerPage="home"|"profiles"|typeof groups[number][2][number][0]

export default function ManagementNav({page,go}:{page:ManagerPage;go:(page:ManagerPage)=>void}){
 const ref=useRef<HTMLElement>(null)
 const [expanded,expand]=useState(false)
 const [open,setOpen]=useState("")
 useEffect(()=>{
  if(!open)return
  function outside(e:Event){if(!ref.current?.contains(e.target as Node))setOpen("")}
  document.addEventListener("pointerdown",outside)
  document.addEventListener("focusin",outside)
  return ()=>{document.removeEventListener("pointerdown",outside);document.removeEventListener("focusin",outside)}
 },[open])
 function choose(id:ManagerPage){setOpen("");expand(false);go(id)}
 return <><button className="nav-toggle" aria-controls="staff-navigation" aria-expanded={expanded} onClick={()=>expand(!expanded)}>{expanded?"Cerrar menú":"Menú de gestión"}<Icon name="down"/></button>
 <nav id="staff-navigation" data-expanded={expanded} className="work-nav" ref={ref} aria-label="Herramientas de gestión" onKeyDown={e=>{
  if(e.key==="Escape"&&open){ref.current?.querySelector<HTMLButtonElement>('[aria-expanded="true"]')?.focus();setOpen("")}
 }}>
  <button aria-current={page==="home"?"page":undefined} onClick={()=>choose("home")}><Icon name="home"/>Inicio</button>
  {groups.map(([group,icon,items])=><div key={group} className="work-group">
   <button aria-expanded={open===group} data-active={items.some(([id])=>id===page)} onClick={()=>setOpen(open===group?"":group)}>
    <Icon name={icon}/>{group}<Icon name="down"/>
   </button>
   {open===group&&<div className="work-options">{items.map(([id,label])=>
    <button key={id} aria-current={page===id?"page":undefined} onClick={()=>choose(id)}>{label}</button>
   )}</div>}
  </div>)}
  <button aria-current={page==="profiles"?"page":undefined} onClick={()=>choose("profiles")}><Icon name="settings"/>Perfiles de evaluación</button>
 </nav></>
}
