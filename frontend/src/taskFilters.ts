export type Scope={academicYear:string;grade:string}
export type TaskSession={created_by:number;status:string;academic_start_year?:number;grade_code?:string|null;correction_state?:string}
export function matchesScope(c:TaskSession,{academicYear,grade}:Scope){
 return (academicYear==="all"||String(c.academic_start_year)===academicYear)&&(!grade||c.grade_code===grade)
}
export function needsReview(c:{correction_state?:string}){
 return c.correction_state==="pending"||c.correction_state==="not_started"
}
