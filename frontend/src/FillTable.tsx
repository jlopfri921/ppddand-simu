export type PublicCell={text:string;editable:boolean;numeric:boolean};
export default function FillTable({headers,rows,values,onChange}:{headers:string[];rows:PublicCell[][];values:string[];onChange:(i:number,v:string)=>void}){
 let index=0;
 return <div style={{overflowX:"auto"}}><table><thead><tr>{headers.map((h,i)=><th key={i} scope="col">{h}</th>)}</tr></thead><tbody>{rows.map((r,i)=><tr key={i}>{r.map((c,j)=>{const k=c.editable?index++:-1;return <td key={j}>{c.editable?<input aria-label={"Fila "+(i+1)+", "+headers[j]} inputMode={c.numeric?"decimal":"text"} maxLength={200} value={values[k]??""} onChange={e=>onChange(k,e.target.value)}/>:c.text}</td>})}</tr>)}</tbody></table></div>
}
