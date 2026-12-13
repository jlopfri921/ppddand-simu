import {useId} from "react";
type Criterion={title:string;levels:{label:string;descriptor:string;points:string}[]};
export default function RubricEvaluation({criteria,levels,onChange,disabled=false}:{criteria:Criterion[];levels:number[];onChange:(levels:number[])=>void;disabled?:boolean}){
 const id=useId();
 const valid=(i:number)=>Number.isInteger(levels[i])&&levels[i]>=0&&levels[i]<criteria[i].levels.length;
 const count=criteria.filter((_,i)=>valid(i)).length;
 return <section className="rubric-evaluation" aria-label="Valoración por criterios">
 <p role="status">{count} de {criteria.length} criterios valorados</p>
 <progress aria-label="Criterios valorados" value={count} max={Math.max(1,criteria.length)}/>
 {criteria.map((criterion,i)=><fieldset className="rubric-criterion" aria-label={criterion.title} key={i} disabled={disabled}>
 <legend>{i+1}. {criterion.title}</legend>
 <p className="rubric-criterion-status">{valid(i)?"Nivel seleccionado: "+criterion.levels[levels[i]].label:"Pendiente de valorar"}</p>
 <div className="rubric-level-grid">{criterion.levels.map((level,j)=><label className="rubric-level" data-selected={levels[i]===j} key={j}>
 <input type="radio" name={id+"-"+i} checked={levels[i]===j} onChange={()=>onChange(criteria.map((_,k)=>k===i?j:levels[k]??-1))}/>
 <span><strong>{level.label}</strong><span className="rubric-points">{level.points} puntos</span><span className="rubric-descriptor">{level.descriptor}</span></span>
 </label>)}</div></fieldset>)}</section>
}
