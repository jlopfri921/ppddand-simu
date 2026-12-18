import React from "react";

type Props={children:React.ReactNode};
type State={failed:boolean};

export default class ErrorBoundary extends React.Component<Props,State>{
 state:State={failed:false};
 static getDerivedStateFromError():State{return {failed:true};}
 render(){
  if(!this.state.failed)return this.props.children;
  return <main><p className="tag">SIMULADOR EDUCATIVO · NO OFICIAL</p><section role="alert" aria-labelledby="interface-error-title"><h1 id="interface-error-title">No se puede mostrar esta pantalla</h1><p>Se ha producido un problema inesperado. Si estabas realizando una prueba, avisa al docente aplicador antes de recargar. Los cambios aún no guardados podrían perderse.</p><button type="button" onClick={()=>{if(window.confirm("¿Recargar la aplicación? Los cambios no guardados podrían perderse."))window.location.reload()}}>Recargar aplicación</button></section></main>;
 }
}
