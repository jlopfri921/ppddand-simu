import {useState} from "react";
type Props={options:string[];labels:string[];value?:number[]|null;disabled?:boolean;onChange:(value:number[]|null)=>void};
export default function SequenceInteraction({options,labels,value,disabled,onChange}:Props){
 const [picked,setPicked]=useState<number|null>(null);
 const [over,setOver]=useState<number|null>(null);
 const values=labels.map((_,i)=>value?.[i]??-1);
 function assign(position:number,option:number){
  if(disabled||position<0||position>=labels.length||!Number.isInteger(option)||option< -1||option>=options.length)return;
  const next=[...values],previous=next.indexOf(option);
  if(option>=0&&previous>=0&&previous!==position)next[previous]=next[position];
  next[position]=option;
  onChange(next.some(n=>n>=0)?next:null);setPicked(null);setOver(null);
 }
 return <fieldset disabled={disabled}><legend>Relaciona o coloca los elementos</legend><p>Arrastra una opción hasta su destino, o selecciónala y pulsa «Colocar». También puedes utilizar los desplegables.</p>
 <div role="group" aria-label="Elementos disponibles" style={{display:"flex",flexWrap:"wrap",gap:"0.5rem"}}>{options.map((text,i)=><button type="button" key={i} draggable={!disabled} aria-pressed={picked===i} onClick={()=>setPicked(p=>p===i?null:i)} onDragStart={e=>{if(disabled){e.preventDefault();return}e.dataTransfer.setData("application/x-ppdd-option",String(i));e.dataTransfer.effectAllowed="move";setPicked(i)}} onDragEnd={()=>{setOver(null);setPicked(null)}}>{text}{values.includes(i)?" (asignado)":""}</button>)}</div>
 <div style={{display:"grid",gap:"0.75rem",marginTop:"1rem"}}>{labels.map((label,i)=><div key={i} onDragOver={e=>{if(!disabled&&e.dataTransfer.types.includes("application/x-ppdd-option")){e.preventDefault();e.dataTransfer.dropEffect="move";setOver(i)}}} onDragLeave={()=>setOver(v=>v===i?null:v)} onDrop={e=>{e.preventDefault();const raw=e.dataTransfer.getData("application/x-ppdd-option");if(/^[0-9]+$/.test(raw))assign(i,Number(raw));setOver(null)}} style={{border:over===i?"2px solid currentColor":"1px dashed currentColor",borderRadius:"0.5rem",padding:"0.75rem"}}><label>{label}<select value={values[i]} onChange={e=>assign(i,Number(e.target.value))}><option value={-1}>Sin asignar</option>{options.map((o,j)=><option key={j} value={j}>{o}</option>)}</select></label><button type="button" disabled={disabled||picked===null} onClick={()=>{if(picked!==null)assign(i,picked)}}>Colocar selección aquí</button></div>)}</div>
 <p role="status">{values.filter(v=>v>=0).length} de {labels.length} asignados.</p></fieldset>
}
