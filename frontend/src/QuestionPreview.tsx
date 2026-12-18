import {useState,useEffect,useRef} from "react";
import Hotspot,{type Zone} from "./Hotspot";
import FillTable from "./FillTable";
import SequenceInteraction from "./SequenceInteraction";
type Cell={text:string;answers:string[];numeric_value:string|null;tolerance:string};
export type PreviewQuestion={type:string;prompt:string;options:string[];option_images?:({id:number;alt:string}|null)[];left_items?:string[];gaps?:string[][];image_id?:number|null;image_alt?:string;zones?:Zone[];table_headers?:string[];table_rows?:Cell[][];correct_index?:number|null;correct_indices?:number[];numeric_value?:string|null;numeric_tolerance?:string;points?:string|number;scoring?:string;case_sensitive?:boolean};
export default function QuestionPreview({q,solutions=false,onAnswered}:{q:PreviewQuestion;solutions?:boolean;onAnswered?:(answered:boolean)=>void}){
 const [choice,setChoice]=useState<number|null>(null),[choices,setChoices]=useState<number[]|null>(null),[values,setValues]=useState<Record<number,string>>({}),[text,setText]=useState("");
 const rows=(q.table_rows??[]).map(r=>r.map(c=>({text:c.text,editable:c.answers.length>0||c.numeric_value!==null,numeric:c.numeric_value!==null})));
 const count=rows.flat().filter(c=>c.editable).length;
 const update=(i:number,v:string)=>setValues(old=>({...old,[i]:v}));
 const sequence=q.type==="matching"||q.type==="ordering";
 const answered=choice!==null||!!choices?.some(n=>n>=0)||Object.values(values).some(v=>v.trim().length>0)||text.trim().length>0;
 const callback=useRef(onAnswered);callback.current=onAnswered;
 useEffect(()=>{callback.current?.(answered)},[answered]);
 return <section><p style={{whiteSpace:"pre-wrap"}}>{q.type!=="cloze"?q.prompt:null}</p>
 {q.type==="hotspot"?q.image_id?<Hotspot src={"/api/teacher/bank/media/"+q.image_id+"/content"} alt={q.image_alt??"Imagen de actividad"} zones={q.zones??[]} value={choice} onChange={setChoice}/>:<p>Seleccione una imagen.</p>
 :q.type==="table_fill"?<FillTable headers={q.table_headers??[]} rows={rows} values={Array.from({length:count},(_,i)=>values[i]??"")} onChange={update}/>
 :q.type==="cloze"?<p style={{whiteSpace:"pre-wrap"}}>{q.prompt.split("___").map((part,i)=><span key={i}>{part}{i<q.prompt.split("___").length-1&&<input aria-label={"Hueco "+(i+1)} maxLength={200} value={values[i]??""} onChange={e=>update(i,e.target.value)} style={{width:"10em",display:"inline-block"}}/>}</span>)}</p>
 :sequence?<SequenceInteraction options={q.options} labels={q.type==="matching"?(q.left_items??[]):q.options.map((_,i)=>"Posición "+(i+1))} value={choices} onChange={setChoices}/>
 :["single_choice","true_false","multiple_choice"].includes(q.type)?<fieldset><legend>Selecciona {q.type==="multiple_choice"?"las respuestas correctas":"una respuesta"}</legend>{q.options.map((o,i)=><label key={i} className="role-option"><input type={q.type==="multiple_choice"?"checkbox":"radio"} checked={q.type==="multiple_choice"?(choices??[]).includes(i):choice===i} onChange={e=>q.type==="multiple_choice"?setChoices(old=>e.target.checked?[...(old??[]),i]:(old??[]).filter(n=>n!==i)):setChoice(i)}/><span style={{minWidth:0,display:"flex",flexDirection:"column",gap:8}}>{o}{q.option_images?.[i]&&<img src={"/api/teacher/bank/media/"+q.option_images[i]!.id+"/content"} alt={q.option_images[i]!.alt} style={{display:"block",maxWidth:"100%",height:"auto",maxHeight:320,objectFit:"contain",objectPosition:"left"}}/>}</span></label>)}</fieldset>
 :q.type==="numeric"?<label>Resultado<input inputMode="decimal" value={text} onChange={e=>setText(e.target.value)}/></label>
 :<label>Respuesta escrita<textarea maxLength={8000} value={text} onChange={e=>setText(e.target.value)}/></label>}
 {solutions&&<aside><h5>Solución docente</h5>{sequence?<ol>{(q.correct_indices??[]).map((v,i)=><li key={i}>{q.type==="matching"?(q.left_items?.[i]??"")+" — ":""}{q.options[v]}</li>)}</ol>
 :q.type==="cloze"?<ol>{(q.gaps??[]).map((g,i)=><li key={i}>{g.join(" / ")}</li>)}</ol>
 :q.type==="numeric"?<p>{q.numeric_value} (tolerancia ± {q.numeric_tolerance??"0"})</p>
 :q.type==="table_fill"?<ol>{(q.table_rows??[]).flat().filter(c=>c.answers.length||c.numeric_value!==null).map((c,i)=><li key={i}>{c.numeric_value!==null?c.numeric_value+" ± "+c.tolerance:c.answers.join(" / ")}</li>)}</ol>
 :q.type==="multiple_choice"?<p>{(q.correct_indices??[]).map(i=>q.options[i]).join(" / ")}</p>
 :q.type==="hotspot"?<p>{q.zones?.[q.correct_index??-1]?.label}</p>
 :q.correct_index!=null?<p>{q.options[q.correct_index]}</p>:<p>Corrección mediante rúbrica.</p>}<p>Puntuación: {q.points??"—"} · {q.scoring==="partial"?"Parcial":"Exacta o rúbrica"}</p></aside>}
 <button type="button" onClick={()=>{setChoice(null);setChoices(null);setValues({});setText("")}}>Reiniciar demostración</button></section>
}
