import {useEffect,useRef} from "react"

export default function WorkspaceDialog({title,closeLabel,dismiss,children}:{title:string;closeLabel:string;dismiss:()=>void;children:React.ReactNode}){
 const ref=useRef<HTMLDialogElement>(null)
 useEffect(()=>{
  const dialog=ref.current!
  dialog.showModal()
  return ()=>dialog.close()
 },[])
 return <dialog className="model-list" ref={ref} aria-labelledby="model-list-heading" onCancel={dismiss}>
   <div className="model-list-head"><h3 id="model-list-heading">{title}</h3>
   <button type="button" onClick={dismiss}>{closeLabel}</button></div>
   <div className="dialog-content">{children}</div>
 </dialog>
}
