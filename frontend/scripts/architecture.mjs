import ts from "typescript";
import fs from "node:fs";
import path from "node:path";
const root=path.resolve("src");
const configPath=ts.findConfigFile(".",ts.sys.fileExists,"tsconfig.json");
if(!configPath) throw Error("Missing tsconfig");
const config=ts.readConfigFile(configPath,ts.sys.readFile);
if(config.error) throw Error("Unreadable tsconfig");
const parsed=ts.parseJsonConfigFileContent(config.config,ts.sys,path.dirname(configPath));
if(parsed.errors.length || !parsed.options.strict) throw Error("Invalid or non-strict TypeScript configuration");
const program=ts.createProgram(parsed.fileNames,parsed.options);
const files=program.getSourceFiles().filter(f=>!f.isDeclarationFile&&path.resolve(f.fileName).startsWith(root+path.sep));
const relative=f=>path.relative(root,f).replaceAll(path.sep,"/");
const graph=new Map();
const inventory=[];
for(const file of files){
  const imports=new Set();
  let functions=0;
  function visit(node){
    if(ts.isFunctionLike(node)) functions++;
    const spec=ts.isImportDeclaration(node)||ts.isExportDeclaration(node)?node.moduleSpecifier:ts.isCallExpression(node)&&node.expression.kind===ts.SyntaxKind.ImportKeyword?node.arguments[0]:undefined;
    if(spec&&ts.isStringLiteral(spec)&&spec.text.startsWith(".")&&!spec.text.endsWith(".css")){
      const resolved=ts.resolveModuleName(spec.text,file.fileName,parsed.options,ts.sys).resolvedModule;
      if(!resolved) throw Error("Unresolved local import: "+relative(file.fileName)+" -> "+spec.text);
      if(path.resolve(resolved.resolvedFileName).startsWith(root+path.sep)) imports.add(relative(resolved.resolvedFileName));
    }
    ts.forEachChild(node,visit);
  }
  visit(file);
  const name=relative(file.fileName);
  graph.set(name,[...imports].sort());
  inventory.push({file:name,lines:file.text.split("\n").length,functions,imports:[...imports].sort()});
}
if(!graph.has("main.tsx")) throw Error("Missing frontend entry point");
const visited=new Set(), active=new Set(),cycles=[];
function walk(name,trail=[]){
  if(active.has(name)){cycles.push([...trail.slice(trail.indexOf(name)),name]);return;}
  if(visited.has(name)) return;
  visited.add(name);active.add(name);
  for(const next of graph.get(name)||[]) walk(next,[...trail,name]);
  active.delete(name);
}
walk("main.tsx");
walk("student-entry.tsx");
const unreachable=[...graph.keys()].filter(n=>!visited.has(n)).sort();
for(const name of graph.keys()) walk(name);
console.log(JSON.stringify({files:inventory.sort((a,b)=>a.file.localeCompare(b.file)),cycles,unreachable},null,2));
console.log("Frontend architecture: "+files.length+" source modules, "+cycles.length+" cycle signals, "+unreachable.length+" modules not reachable from entry point");
