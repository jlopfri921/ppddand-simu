export type Space={id:string;name:string;description:string};
export type Identity={center_name:string|null;official_assessment:false;version:string};
function record(value:unknown):value is Record<string,unknown>{
 return typeof value==="object"&&value!==null&&!Array.isArray(value);
}
export function parseIdentity(value:unknown):Identity{
 if(!record(value)||value.official_assessment!==false||typeof value.version!=="string"||(value.center_name!==null&&typeof value.center_name!=="string"))throw Error("Identificación institucional no disponible");
 return {center_name:value.center_name,official_assessment:false,version:value.version};
}
export function parseSpaces(value:unknown):Space[]{
 if(!record(value)||!Array.isArray(value.spaces))throw Error("Espacios no disponibles");
 const ids=new Set<string>();
 return value.spaces.map((item:unknown)=>{
  if(!record(item)||typeof item.id!=="string"||!item.id||ids.has(item.id)||typeof item.name!=="string"||typeof item.description!=="string")throw Error("Espacios no disponibles");
  ids.add(item.id);
  return {id:item.id,name:item.name,description:item.description};
 });
}
export async function publicJson(url:string,signal:AbortSignal):Promise<unknown>{
 const response=await fetch(url,{cache:"no-store",signal});
 if(!response.ok)throw Error("Servicio no disponible");
 return response.json();
}
