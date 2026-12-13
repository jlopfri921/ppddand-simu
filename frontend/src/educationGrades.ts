// Stable codes shared by the teacher and administration interfaces.
export const gradeOptions=[
 ...Array.from({length:6},(_,i)=>({code:"primary_"+(i+1),label:(i+1)+".º Primaria"})),
 ...Array.from({length:4},(_,i)=>({code:"eso_"+(i+1),label:(i+1)+".º ESO"})),
 ...Array.from({length:2},(_,i)=>({code:"bach_"+(i+1),label:(i+1)+".º Bachillerato"})),
 {code:"other",label:"Otros"}
];
export function gradeLabel(code?:string|null){return gradeOptions.find(g=>g.code===code)?.label??"Sin clasificar"}
