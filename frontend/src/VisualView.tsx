import {type DataTable,TableView} from "./DataTables";
import {type DataChart,ChartView} from "./DataCharts";
import {type Geometry,type MathExpression,GeometryView,ExpressionView} from "./MathResources";
export type VisualResources={geometries?:Geometry[];expressions?:MathExpression[];charts?:DataChart[];tables?:DataTable[];image_ids?:number[]};
export type VisualStimulus=Omit<VisualResources,"image_ids">&{text?:string;images?:{id:number;alt:string}[]};
export function VisualView({stimulus,student=false}:{stimulus:VisualStimulus;student?:boolean}){
return <>{stimulus.images?.map(i=><img key={i.id} src={(student?"/api/student/images/":"/api/teacher/bank/media/")+i.id+"/content"} alt={i.alt} style={{display:"block",maxWidth:"100%",height:"auto"}}/>)}{stimulus.tables?.map((t,i)=><TableView key={i} table={t}/>)}{stimulus.charts?.map((c,i)=><ChartView key={i} chart={c}/>)}{stimulus.geometries?.map((g,i)=><GeometryView key={i} g={g}/>)}{stimulus.expressions?.map((e,i)=><ExpressionView key={i} e={e}/>)}</>
}
