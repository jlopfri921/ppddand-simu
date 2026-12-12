import { chromium } from "playwright";
import assert from "node:assert/strict";
const browser=await chromium.launch({headless:true});
try {
 const page=await browser.newPage();
 const failures=[];
 page.on("pageerror",e=>failures.push(e.message));
 const subject={id:1,name:"Francés"};
 const rubric={version_id:10,subject_id:1,content:{title:"Rúbrica sintética",criteria:[{levels:[{points:"0"},{points:"3"}]}]}};
 const questions=[1,2].map(id=>({id,version_id:id,version:1,review_status:"validated",content:{title:"Pregunta escrita "+id,prompt:"Respuesta "+id,type:"open_text",points:"3",stimulus:""}}));
 let saved;
 await page.route("**/api/**",async route=>{
  const path=new URL(route.request().url()).pathname;
  const method=route.request().method();
  let data;
  if(path==="/api/health")data={database:"postgresql"};
  else if(path==="/api/spaces")data={spaces:[{id:"manager",name:"Gestor",description:"Docente"}]};
  else if(path==="/api/teacher/me")data={id:1,idea_id:"ci_browser",roles:["manager"]};
  else if(path==="/api/teacher/spaces/manager")data={message:"Gestor"};
  else if(path==="/api/teacher/convocations/catalog")data={subjects:[subject],groups:[],years:[]};
  else if(path==="/api/teacher/rubrics")data={rubrics:[rubric]};
  else if(path==="/api/teacher/bank/questions")data={questions};
  else if(path==="/api/teacher/bank/stimuli")data={stimuli:[]};
  else if(path==="/api/teacher/bank/media")data={media:[]};
  else if(path==="/api/teacher/exam-models/composite"&&method==="POST"){saved=route.request().postDataJSON();data={version_id:99,question_count:2};}
  else {await route.fulfill({status:200,json:{convocations:[],models:[],groups:[],campaigns:[],media:[]}});return;}
  await route.fulfill({json:data});
 });
 await page.goto(process.env.BROWSER_BASE_URL||"http://127.0.0.1:8080");
 await page.getByRole("button",{name:"Acceso docente"}).click();
 await page.getByRole("button",{name:"Consultar espacio"}).click();
 await page.getByRole("button",{name:"Constructor de exámenes"}).click();
 await page.getByLabel("Materia",{exact:true}).selectOption("1");
 await page.getByLabel("Código",{exact:true}).fill("CI-BROWSER");
 await page.getByLabel("Título",{exact:true}).fill("Modelo de prueba");
 for(const q of questions)await page.locator("article").filter({has:page.getByText(q.content.title,{exact:true})}).getByRole("button",{name:"Añadir a unidad",exact:true}).click();
 await page.getByRole("button",{name:"Añadir rúbrica agrupada"}).click();
 await page.getByLabel("Rúbrica",{exact:true}).selectOption("10");
 await page.getByRole("checkbox",{name:"Pregunta escrita 1",exact:true}).check();
 await page.getByRole("checkbox",{name:"Pregunta escrita 2",exact:true}).check();
 assert.equal(await page.getByRole("button",{name:"Quitar",exact:true}).first().isDisabled(),true);
 await page.getByRole("button",{name:"Guardar modelo completo"}).click();
 await page.getByText("Modelo guardado: versión 99",{exact:false}).waitFor();
 assert.deepEqual(saved.units[0].question_version_ids,[1,2]);
 assert.deepEqual(saved.units[0].grouped_rubrics[0].question_version_ids,[1,2]);
 assert.equal(saved.units[0].grouped_rubrics[0].rubric_version_id,10);
 assert.deepEqual(failures,[]);
 console.log("Grouped builder browser test passed (mock API)");
} finally {await browser.close();}
