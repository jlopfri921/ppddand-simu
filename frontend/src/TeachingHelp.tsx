import {useState} from "react"
import {Icon} from "./ManagementNav"
import "./teaching.css"

const actions=[
 ["manager","activity","guide","Crear una actividad","Pregunta, criterios y rúbrica"],
 ["manager","guide","design","Preparar un examen","Ejemplos y creación guiada de 2.º ESO"],
 ["manager","plan","calendar","Programar una prueba","Grupos, materias y horarios"],
 ["applicator",undefined,"calendar","Aplicar una prueba","Tarjetas, tiempos y entregas"],
 ["corrector","pending","corrector","Corregir respuestas","Abrir las pruebas pendientes"],
 ["analysis",undefined,"analysis","Consultar resultados","Grupos, materias y competencias"],
 ["results",undefined,"library","Preparar informes","Consulta y descarga"]
] as const
export type Direct="activity"|"guide"|"plan"
export function Actions({allowed,busy,open}:{allowed:Set<string>,busy:boolean,open:(r:string,t?:Direct|"pending")=>void}){
 return <div className="daily-actions">{actions.filter(([r])=>allowed.has(r)).map(([r,t,icon,name,copy])=>
 <button key={name} disabled={busy} onClick={()=>open(r,t)}><Icon name={icon}/><span><b>{name}</b><small>{copy}</small></span></button>)}</div>
}

const tips:Record<string,string[]> = {
 home:["Primeros pasos","Elige una tarea. En Mis tareas aparecen los recuentos de todos los cursos. Los botones de perfil abren el espacio completo.","Ejemplo de ensayo · Prepara dos partes de Matemáticas para 2.º A y comprueba la entrega con cuentas ficticias."],
 manager:["Antes de empezar","Si ya tienes modelos, elige Programar simulacro. Para crear uno nuevo, usa Creación guiada o el constructor para otros niveles.","Un modelo contiene las preguntas. Una convocatoria es la prueba programada para un grupo. Una serie reúne las partes de varias jornadas."],
 bank:["Cómo crear una actividad","Selecciona materia y tipo. Para una pregunta abierta, vincula una rúbrica y describe cada nivel. Revisa los criterios antes de guardar.","Ejemplo · Explica por qué el consumo bajó de 80 a 60 litros. Valora si identifica la diferencia y justifica el cálculo."],
 plan:["Qué opción elegir","Planificar jornadas organiza una o varias materias. Convocar un modelo programa una única prueba. Series creadas permite consultar lo preparado.","Si faltan modelos, revisa el nivel, la materia y la publicación. Para probar con borradores de ejemplo selecciona Ensayo técnico y utiliza datos ficticios."],
 guide:["Cómo preparar el examen","Elige un ejemplo o redacta tu propio texto. Añade preguntas, revisa la puntuación y guarda el borrador. Para otros niveles utiliza Exámenes → Constructor de exámenes."],
 applicator:["Antes de abrir el acceso","Comprueba grupo, parte, audio y tiempo individual. Una plaza identifica un puesto numerado. Entrega la tarjeta de esa parte al alumno correspondiente.","Cerrar el acceso impide nuevas entradas. Antes de finalizar, comprueba los guardados y las entregas."],
 corrector:["Cómo corregir","Elige una prueba pendiente y comprueba la rúbrica. Lee la respuesta, selecciona el nivel alcanzado y guarda. Revisa el recuento al terminar."],
 analysis:["Cómo leer los resultados","Filtra por grupo y materia. Contrasta el número de entregas y las correcciones pendientes antes de comparar resultados."],
 results:["Antes de descargar","Elige el ámbito y revisa el número de participantes. Comprueba los datos agregados y el destinatario antes de compartir el informe."],
 convocations:["Preparar al grupo","Selecciona la prueba programada, genera las tarjetas y revisa el tiempo de cada puesto antes de repartirlas. Una tarjeta corresponde a una parte."]
}
export function TeachingHelp({compact,topic,advanced,toggle}:{compact:boolean,topic:string,advanced:boolean,toggle:()=>void}){
 const [show,setShow]=useState(false)
 const [title,...lines]=tips[topic]??tips.manager
 return <div className={"teaching-tools"+(compact?" teaching-compact":"")}>
 {(!compact||topic==="plan"||show)&&<div role="group" aria-label="Modo de trabajo">{["Sencillo","Avanzado"].map((label,i)=><button key={label} aria-pressed={advanced===!!i} onClick={()=>{if(advanced!==!!i)toggle()}}>{label}</button> )}</div>}
 <button aria-expanded={show} onClick={()=>setShow(!show)}>{show?"Cerrar ayuda":"Ayuda rápida"}</button>
 {show&&<div className="daily-tip"><b>{title}</b>{lines.map(line=><p key={line}>{line}</p>)}<small>El modo sencillo muestra accesos directos y la planificación paso a paso. El avanzado da prioridad a los perfiles y muestra la planificación completa. Tus permisos se mantienen.</small></div>}
 </div>
}
