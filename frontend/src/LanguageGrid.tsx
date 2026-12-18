import {useEffect,useState} from "react"
import {request} from "./Workbench"

export type ClassGroup={id:number;name:string;capacity:number;grade_code?:string}
export type Language={id:number;code:string;name:string;language?:string}
export type Allocation={group_id:number;total:number;counts:Record<number,number>}
export function assigned(r:Allocation){return Object.values(r.counts).reduce((a,b)=>a+b,0)}
export function validRows(rows:Allocation[],groups:ClassGroup[],langs:Language[]){
 return !!rows.length&&rows.every(r=>Number.isInteger(r.total)&&r.total>0&&r.total<=(groups.find(g=>g.id===r.group_id)?.capacity??0)
  &&assigned(r)===r.total&&Object.entries(r.counts).every(([id,n])=>langs.some(l=>l.id===Number(id))&&Number.isInteger(n)&&n>=0))
}
export function LanguageGrid({groups,langs,rows,change}:{groups:ClassGroup[];langs:Language[];rows:Allocation[];change:(rows:Allocation[])=>void}){
 const [revision,setRevision]=useState(-1),[message,notify]=useState(""),[busy,setBusy]=useState(false)
 const [saved,store]=useState<Allocation[]>([])
 useEffect(()=>{
  let active=true
  request("workspace/languages").then(d=>{
   if(active){setRevision(d.revision);store(d.content?.rows??[])}
  }).catch(()=>{if(active)notify("No se pudo consultar el reparto guardado.")})
  return ()=>{active=false}
 },[])
 const ready=validRows(rows,groups,langs)
 function update(next:Allocation[]){change(next);notify("")}
 async function save(){
  setBusy(true)
  try{
   const d=await request("workspace/languages",{revision,content:{rows}},"PUT")
   store(rows);setRevision(d.revision);notify("Reparto guardado. Puedes recuperarlo en Programar simulacro.")
  }catch(e){notify((e as Error).message)}finally{setBusy(false)}
 }
 return <fieldset className="lang-grid" disabled={busy}>
 <legend>Alumnado por clase e idioma</legend>
 <p>Marca las clases e indica el total real. Escribe 0 si no hay alumnado de un idioma. Las plazas son las mismas en todas las partes.</p>
 {saved.length>0&&<button type="button" onClick={()=>{
  if(!validRows(saved,groups,langs)){notify("El reparto guardado contiene grupos o idiomas que no están disponibles. Revisa las clases.");return}
  update(saved)
 }}>Recuperar reparto guardado</button>}
 {!groups.length&&<p>No hay grupos compatibles en el curso activo.</p>}
 {groups.map(g=>{
  const r=rows.find(x=>x.group_id===g.id)
  const patch=(data:Partial<Allocation>)=>update(rows.map(x=>x===r?{...x,...data}:x))
  let start=1
  const difference=r?r.total-assigned(r):0
  return <div key={g.id} className="lang-row">
   <label className="role-option"><input type="checkbox" checked={!!r} onChange={()=>update(r?rows.filter(x=>x!==r):[...rows,{group_id:g.id,total:g.capacity,counts:{}}])}/>{g.name} · máx. {g.capacity}</label>
   {r&&<>
    <label>Total<input aria-label={g.name+" · Total"} type="number" min={1} max={g.capacity} value={r.total||""} onChange={e=>patch({total:Number(e.target.value)})}/></label>
    {langs.map(l=>{
     const n=r.counts[l.id]??0,first=start
     start+=n
     return <label key={l.id}>{l.name}<input aria-label={g.name+" · "+l.name} type="number" min={0} max={g.capacity} placeholder="0" value={r.counts[l.id]??""}
      onChange={e=>patch({counts:{...r.counts,[l.id]:Number(e.target.value)}})}/>
      <small>{n>0?"Plazas "+first+"–"+(start-1):"Sin plazas"}</small></label>
    })}
    <strong role="status">{r.total<1||r.total>g.capacity?"Revisa el total":difference>0?"Faltan "+difference:difference<0?"Sobran "+(-difference):"✓ "+r.total+" asignados"}</strong>
   </>}
  </div>
 })}
 <div className="lang-totals">{langs.map(l=><span key={l.id}>{l.name} · {rows.reduce((n,r)=>n+(r.counts[l.id]??0),0)}</span>)}<strong>Total · {rows.reduce((n,r)=>n+r.total,0)}</strong></div>
 <button type="button" disabled={!ready||revision<0} onClick={()=>void save()}>Guardar reparto</button>
 <small> Se guarda un reparto por docente. Las series ya creadas se mantienen.</small>
 {message&&<p role="status">{message}</p>}
 </fieldset>
}
export function StarterLanguages(){
 const [rows,setRows]=useState<Allocation[]>([])
 const [catalog,set]=useState<{groups:ClassGroup[];subjects:Language[]}>()
 const [error,fail]=useState("")
 useEffect(()=>{request("convocations/catalog").then(set).catch(e=>fail(e.message))},[])
 return catalog?<LanguageGrid groups={catalog.groups.filter(g=>g.grade_code==="eso_2")} langs={catalog.subjects.filter(s=>["ENG","FRA"].includes(s.code)).sort((a,b)=>a.id-b.id)} rows={rows} change={setRows}/>:<p>{error||"Consultando clases…"}</p>
}
