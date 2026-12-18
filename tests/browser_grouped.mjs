import { chromium } from "playwright";
import assert from "node:assert/strict";
import {readFile} from "node:fs/promises";
const browser=await chromium.launch({headless:true});
try {
 const page=await browser.newPage();
 const failures=[];
 page.on("pageerror",e=>failures.push(e.message));
 const subject={id:1,name:"Francés"};
 const rubric={id:5,version:2,version_id:10,subject_id:1,content:{title:"Rúbrica sintética",criteria:[{levels:[{points:"0"},{points:"3"}]}]}};
 const questions=[1,2].map(id=>({id,version_id:id,version:1,review_status:"validated",content:{title:"Pregunta escrita "+id,prompt:"Respuesta "+id,type:"open_text",points:"3",stimulus:""}}));
 questions[0].content.curriculum={profile:"Perfil A",specific_competencies:["CE1","CE2"],assessment_criteria:["CR1"],basic_knowledge:["SB1"],cognitive_processes:["Inferencia"],skill:"Comprensión"};
 questions[0].content.difficulty="advanced";
 questions[0].content.difficulty_basis="documented";
 questions[1].content.curriculum={profile:"Perfil B",specific_competencies:["CE1"]};
 questions[1].content.difficulty="intermediate";
 let saved, savedRubric, savedQuestion, inlineQuestion, inlineRevision, quickRubric;
 const profileFixture={schema_version:1,key:"ci-browser-profile",title:"Perfil sintético navegador",reference_kind:"synthetic_training",academic_year:null,references:[],presentation:{template:"modern",layout:"columns",density:"comfortable",palette:"neutral",show_timer:true,show_progress:true},structure:{modes:["training"],durations:[30,45],default_duration:45,listening_modes:["individual"],warning_minutes:[5,1]}};
 let profileEntries=[{id:701,owner_id:1,version_id:702,revision:1,key:profileFixture.key,status:"approved",content:profileFixture}];
 let profileImported=null;

 let multiSession=true;
 const templateFixture={id:501,card_count:1,created_by:1,title:"Convocatoria visual CI",group_name:"2 ESO A",subject_name:"Francés",part:"Parte 1",purpose:"technical",scheduled_at:"2026-01-01T10:00:00Z",duration_minutes:60,status:"draft",exam_version_id:null,campaign_id:null,visual_template:"modern"};
 let templateWrites=0;

 const oldRubric={id:9,version:1,content:{title:"Rúbrica histórica",criteria:[{levels:[{points:"0"},{points:"6"}]}]}};
 const oldQuestions=[101,102].map((version_id,i)=>({id:i+1,version_id,subject_id:1,version:1,review_status:"validated",content:{title:"Pregunta histórica "+(i+1),prompt:"Texto histórico",type:"open_text",points:"5",stimulus:""}}));
 let historicalReads=0,rubricReads=0;
 await page.route("**/api/**",async route=>{
  const path=new URL(route.request().url()).pathname;
  const method=route.request().method();
  let data;
  if(path==="/api/health")data={database:"postgresql"};
  else if(path==="/api/spaces")data={spaces:[{id:"manager",name:"Gestor",description:"Docente"}]};
  else if(path==="/api/teacher/me")data={id:1,idea_id:"ci_browser",roles:["manager"]};
  else if(path==="/api/teacher/spaces/manager")data={message:"Gestor"};
  else if(path==="/api/teacher/convocations")data={convocations:multiSession?[templateFixture,{...templateFixture,id:502,status:"open",title:"Otra sesión"}]:[templateFixture]};
  else if(path==="/api/teacher/convocations/501/visual-template"&&method==="PUT"){templateFixture.visual_template=route.request().postDataJSON().visual_template;templateWrites++;data={ok:true,visual_template:templateFixture.visual_template};}
  else if(path==="/api/teacher/convocations/501/participants"&&method==="GET")data={participants:[{position:1}]};
  else if(path==="/api/teacher/convocations/501/open"&&method==="POST"){templateFixture.status="open";data={ok:true};}
  else if(path==="/api/teacher/bank/questions/inventory")data={subjects:[{id:1,code:"LCL",name:"Lengua CI",active:true},{id:2,code:"MAT",name:"Matemáticas CI",active:true}],counts:{question_entities:5,revisions:8},groups:[{subject_id:1,subject_code:"LCL",subject_name:"Lengua CI",provenance:"teacher_original",review_status:"validated",question_type:"single_choice",question_count:2},{subject_id:1,subject_code:"LCL",subject_name:"Lengua CI",provenance:"released_resource_digitized",review_status:"validated",question_type:"single_choice",question_count:1},{subject_id:1,subject_code:"LCL",subject_name:"Lengua CI",provenance:"ai_assisted_draft",review_status:"draft",question_type:"open_text",question_count:2}]};
  else if(path==="/api/teacher/bank/media/inventory")data={counts:{media_count:3,unique_hashes:2,audio_count:3,unique_audio_hashes:2,reviewed_audio_hashes:1},duplicates:{duplicate_hash_groups:1,duplicate_records:1},groups:[{subject_id:1,subject_code:"LCL",subject_name:"Lengua CI",provenance:"unclassified",review_status:"validated",mime_type:"audio/wav",media_count:2,unique_hashes:1},{subject_id:1,subject_code:"LCL",subject_name:"Lengua CI",provenance:"released_transfer",review_status:"unreviewed",mime_type:"audio/mpeg",media_count:1,unique_hashes:1}]};
  else if(path==="/api/teacher/profile-management/approved")data={profiles:profileEntries.filter(p=>p.status==="approved")};
  else if(path==="/api/teacher/profile-management"){if(method==="POST"){profileImported=route.request().postDataJSON();profileEntries.push({id:703,owner_id:1,version_id:704,revision:1,key:profileImported.key,status:"draft",content:profileImported});data={id:703,version_id:704,revision:1,status:"draft"};}else data={profiles:profileEntries,user_id:1};}
  else if(path==="/api/teacher/profile-management/versions/704/status"){const body=route.request().postDataJSON();assert.equal(body.expected_status,"draft");assert.equal(body.status,"in_review");assert.equal(body.note,"Revisión sintética");profileEntries[1].status=body.status;data={version_id:704,status:body.status};}
  else if(path==="/api/teacher/profile-management/versions/704/events")data={events:[{id:1,status:"draft",actor_id:1,note:"Nueva revisión",created_at:"2026-01-01T10:00:00Z"},{id:2,status:"in_review",actor_id:1,note:"Revisión sintética",created_at:"2026-01-01T10:01:00Z"}]};
  else if(path==="/api/teacher/convocations/catalog")data={subjects:[subject],groups:[],years:[]};
  else if(path==="/api/teacher/rubrics"){if(method==="POST"){savedRubric=route.request().postDataJSON();if(savedRubric.title==="Rúbrica integrada CI"){quickRubric={id:188,version_id:189,version:1,subject_id:1,content:savedRubric};data={id:188,version_id:189,version:1};}else data={id:88,version_id:89,version:1};}else data={rubrics:[rubric,...(quickRubric?[quickRubric]:[])],user_id:1};}
  else if(path==="/api/teacher/rubrics/5/versions"){rubricReads++;data={versions:[{id:10,version:2,content:rubric.content},oldRubric]};}
  else if(path==="/api/teacher/exam-drafts")data={drafts:[{id:77,subject_id:1,title:"Borrador histórico",revision:1,updated_at:"2026-01-01T00:00:00Z"}]};
  else if(path==="/api/teacher/exam-drafts/77"){
   if(method==="PUT"){data={id:77,revision:2};}
   else data={id:77,subject_id:1,revision:1,payload:{subject_id:1,code:"CI-HISTORIC",title:"Modelo histórico",instructions:"",result_scale:100,units:[{title:"Unidad histórica",stimulus_version_id:null,question_version_ids:[101,102],grouped_rubrics:[{title:"Bloque histórico",rubric_version_id:9,question_version_ids:[101,102]}],weight:null,points_override:{}}],evaluation:{mode:"faithful",duration_minutes:60,warning_minutes:[10,5,1]}}};
  }
  else if(path==="/api/teacher/bank/questions/versions/101/detail"||path==="/api/teacher/bank/questions/versions/102/detail"){historicalReads++;data=oldQuestions.find(q=>q.version_id===Number(path.split("/").at(-2)));}
  else if(path==="/api/teacher/bank/questions/versions/191/detail")data={id:190,version_id:191,version:1,subject_id:1,owner_id:1,review_status:"draft",content:inlineQuestion};
  else if(path==="/api/teacher/bank/questions/190/versions"&&method==="POST"){inlineRevision=route.request().postDataJSON();data={id:190,version_id:192,version:2};}
  else if(path==="/api/teacher/bank/questions"){if(method==="POST"){savedQuestion=route.request().postDataJSON();if(savedQuestion.title==="Pregunta integrada CI"){inlineQuestion=savedQuestion;data={id:190,version_id:191,version:1};}else data={id:90,version_id:91,version:1};}else data={questions:[...questions.map(q=>({...q,subject_id:1,content:{...q.content,tags:[]}})),...(inlineQuestion?[{id:190,version_id:inlineRevision?192:191,version:inlineRevision?2:1,subject_id:1,owner_id:1,review_status:"draft",content:inlineRevision??inlineQuestion}]:[])],user_id:1};}
  else if(path==="/api/teacher/ai/configuration")data={enabled:false,models:[]};
  else if(path==="/api/teacher/ai/batches")data={batches:[]};
  else if(/^\/api\/teacher\/bank\/questions\/versions\/\d+\/review$/.test(path)){await route.fulfill({status:404,json:{detail:"Sin revisión sintética"}});return;}
  else if(path==="/api/teacher/bank/stimuli")data={stimuli:[]};
  else if(path==="/api/teacher/bank/media")data={media:[]};
  else if(path==="/api/teacher/exam-models/composite"&&method==="POST"){saved=route.request().postDataJSON();data={version_id:99,question_count:2};}
  else {await route.fulfill({status:200,json:{convocations:[],models:[],groups:[],campaigns:[],media:[]}});return;}
  await route.fulfill({json:data});
 });
 await page.goto(process.env.BROWSER_BASE_URL||"http://127.0.0.1:8080");
 await page.getByRole("button",{name:"Acceso docente"}).click();
 const tasks=page.getByRole("group",{name:"Accesos a mis tareas"});
 await tasks.getByRole("button",{name:"Por preparar 1"}).click();
 const sessionState=page.getByLabel("Estado de convocatoria",{exact:true});
 await page.getByRole("heading",{name:"Convocatoria visual CI"}).waitFor();
 assert.equal(await sessionState.inputValue(),"draft");
 await page.getByPlaceholder("Título, grupo o materia").fill("frances");
 await page.getByRole("heading",{name:"Convocatoria visual CI"}).waitFor();
 await sessionState.selectOption("closed");
 await page.getByText("No hay convocatorias con estos filtros.").waitFor();
 await page.getByRole("button",{name:"Quitar filtros",exact:true}).click();
 await page.getByRole("heading",{name:"Convocatoria visual CI"}).waitFor();
 const sessions=page.locator(".session-row");
 assert.equal(await sessions.count(),2);
 await sessions.getByRole("button",{name:"Gestionar SIM-501"}).click();
 await sessions.getByRole("button",{name:"Gestionar SIM-502"}).click();
 assert.equal(await sessions.locator("button[aria-expanded=true]").count(),1);
 multiSession=false;
 await page.getByRole("button",{name:"Volver al escritorio"}).click();
 assert.equal(await tasks.getByRole("button",{name:/corregir|supervisar/}).count(),0);
 await page.locator("article").filter({has:page.getByRole("heading",{name:"Gestor",exact:true})}).getByRole("button",{name:"Abrir Gestor",exact:true}).click();
 const toolsNav=page.getByRole("navigation",{name:"Herramientas de gestión"});
 await toolsNav.waitFor();
 await page.setViewportSize({width:1366,height:768});
 assert.ok(await toolsNav.evaluate(n=>n.scrollHeight<=n.clientHeight+1&&n.scrollWidth<=n.clientWidth+1));
 await toolsNav.getByRole("button",{name:"Bibliotecas",exact:true}).click();
 const libraryRows=toolsNav.locator(".work-options button");
 assert.equal(await libraryRows.count(),6);
 assert.ok(await libraryRows.evaluateAll(rows=>rows.every((r,i)=>!i||r.getBoundingClientRect().top>=rows[i-1].getBoundingClientRect().bottom-1)));
 await page.keyboard.press("Escape");
 assert.equal(await libraryRows.count(),0);
 await page.setViewportSize({width:390,height:844});
 const toggleNav=page.getByRole("button",{name:"Menú de gestión"});
 await toggleNav.click();
 await toolsNav.getByRole("button",{name:"Inicio",exact:true}).click();
 assert.ok(await toolsNav.isHidden());
 await page.setViewportSize({width:1280,height:720});
 await page.getByRole("navigation",{name:"Herramientas de gestión"}).getByRole("button",{name:"Aplicación",exact:true}).click();
 await page.getByRole("navigation",{name:"Herramientas de gestión"}).getByRole("button",{name:"Convocatorias",exact:true}).click();
 const picker=page.getByRole("group",{name:"Plantilla visual de la prueba"});
 await picker.waitFor();
 assert.equal(await picker.getByRole("radio",{name:/Moderna/}).isChecked(),true);
 assert.equal(await picker.getByRole("button",{name:"Guardar plantilla"}).isDisabled(),true);
 await picker.getByRole("radio",{name:/Clásica/}).check();
 await picker.getByRole("button",{name:"Guardar plantilla"}).click();
 await picker.getByText("Plantilla guardada",{exact:true}).waitFor();
 assert.equal(templateFixture.visual_template,"classic");
 assert.equal(templateWrites,1);
 await page.getByRole("button",{name:"Actualizar",exact:true}).click();
 assert.equal(await picker.getByRole("radio",{name:/Clásica/}).isChecked(),true);
 page.once("dialog",dialog=>dialog.accept());
 await page.getByRole("button",{name:"Abrir prueba",exact:true}).click();
 await picker.waitFor({state:"detached"});
 assert.equal(templateFixture.status,"open");
 assert.equal(templateWrites,1);
 await page.getByText(/Abierta.*Plantilla: Clásica/).waitFor();
 console.log("Manager template picker save, reload and open lock passed (mock API)");
 await page.getByRole("navigation",{name:"Herramientas de gestión"}).getByRole("button",{name:"Bibliotecas",exact:true}).click();
 await page.getByRole("button",{name:"Inventario de contenidos",exact:true}).click();
 await page.getByText("Preguntas originales docentes validadas: 2 / 1000",{exact:true}).waitFor();
 await page.getByText("Audios únicos con revisión favorable: 1 / 150",{exact:true}).waitFor();
 await page.getByText("Matemáticas CI: 0 preguntas, 0 validadas; 0 registros de audio.",{exact:true}).waitFor();
 assert.equal(await page.getByRole("progressbar",{name:"Objetivo de preguntas originales"}).getAttribute("value"),"2");
 await page.getByRole("combobox",{name:"Materia del desglose"}).selectOption("2");
 await page.getByText("No hay preguntas en el desglose.",{exact:true}).waitFor();
 await page.getByText("No hay recursos en el desglose.",{exact:true}).waitFor();
 await page.getByRole("combobox",{name:"Materia del desglose"}).selectOption("0");
 await page.getByText("Liberado digitalizado",{exact:true}).waitFor();
 await page.getByText("Sin clasificar",{exact:true}).waitFor();
 await page.getByRole("button",{name:"Actualizar inventario"}).click();
 await page.getByText("Preguntas originales docentes validadas: 2 / 1000",{exact:true}).waitFor();
 console.log("Inventory coverage, origin separation, empty subject and refresh passed (mock API)");
 await page.getByRole("button",{name:"Perfiles de evaluación",exact:true}).click();
 await page.getByRole("heading",{name:"Perfiles de evaluación",exact:true}).waitFor();
 const originalProfile=page.locator("article").filter({has:page.getByRole("heading",{name:profileFixture.title,exact:true})});
 const profileDownload=page.waitForEvent("download");
 await originalProfile.getByRole("button",{name:"Exportar JSON",exact:true}).click();
 const profileFile=await profileDownload;
 assert.equal(profileFile.suggestedFilename(),"perfil-ci-browser-profile-r1.json");
 assert.deepEqual(JSON.parse(await readFile(await profileFile.path(),"utf8")),profileFixture);
 const importedProfile={...profileFixture,key:"ci-import-profile",title:"Perfil importado CI"};
 const fileInput=page.getByLabel("Importar perfil JSON");
 await fileInput.setInputFiles({name:"invalid.json",mimeType:"application/json",buffer:Buffer.from("[]")});
 await page.getByText("Se requiere un objeto JSON de perfil",{exact:true}).waitFor();
 assert.equal(profileImported,null);
 page.once("dialog",dialog=>dialog.accept());
 await fileInput.setInputFiles({name:"profile.json",mimeType:"application/json",buffer:Buffer.from(JSON.stringify(importedProfile))});
 await page.getByText("Perfil importado como borrador",{exact:true}).waitFor();
 assert.deepEqual(profileImported,importedProfile);
 const importedCard=page.locator("article").filter({has:page.getByRole("heading",{name:importedProfile.title,exact:true})});
 const send=importedCard.getByRole("button",{name:"Enviar a revisión",exact:true});
 assert.equal(await send.isDisabled(),true);
 await importedCard.getByLabel("Justificación").fill("Revisión sintética");
 await send.click();
 await page.getByText("Estado actualizado",{exact:true}).waitFor();
 assert.equal(await importedCard.getByRole("button",{name:"Aprobar",exact:true}).count(),0);
 await importedCard.getByRole("button",{name:"Historial de decisiones",exact:true}).click();
 await importedCard.getByText(/in_review · Gestor 1/).waitFor();
 console.log("Profile JSON export/import and review controls passed (mock API)");
 await page.getByRole("navigation",{name:"Herramientas de gestión"}).getByRole("button",{name:"Exámenes",exact:true}).click();
 await page.getByRole("button",{name:"Constructor de exámenes"}).click();
 await page.getByRole("heading",{name:"Constructor de exámenes",exact:true}).waitFor();
 await page.getByRole("combobox",{name:/^Materia/}).selectOption("1");
 await page.getByLabel("Código",{exact:true}).fill("CI-BROWSER");
 await page.getByLabel("Título",{exact:true}).fill("Modelo de prueba");
 const minutes=page.getByRole("combobox",{name:/^Minutos/});
 assert.equal(await minutes.inputValue(),"60");
 await minutes.selectOption("30");
 assert.equal(await minutes.inputValue(),"30");
 const modality=page.getByRole("combobox",{name:/^Modalidad/});
 await modality.selectOption("training");
 await page.getByRole("spinbutton",{name:/^Minutos/}).fill("45");
 await modality.selectOption("faithful");
 assert.equal(await minutes.inputValue(),"60");
 await minutes.selectOption("30");
 const profileSelect=page.getByRole("combobox",{name:"Perfil de evaluación",exact:true});
 await profileSelect.locator('option[value="702"]').waitFor({state:"attached"});
 await profileSelect.selectOption("702");
 assert.equal(await modality.inputValue(),"training");
 assert.equal(await page.getByRole("spinbutton",{name:/^Minutos/}).inputValue(),"45");
 await page.getByRole("spinbutton",{name:/^Minutos/}).fill("60");
 await page.getByRole("alert").filter({hasText:"no son compatibles"}).waitFor();
 await page.getByRole("spinbutton",{name:/^Minutos/}).fill("45");
 await profileSelect.selectOption("0");
 await modality.selectOption("faithful");
 await minutes.selectOption("30");
 for(const q of questions)await page.locator("article").filter({has:page.getByText(q.content.title,{exact:true})}).getByRole("button",{name:"Añadir a unidad",exact:true}).click();
 // Preview both layouts and return without changing the model.
 await page.getByRole("button",{name:"Vista previa del examen completo",exact:true}).click();
 const fullPreview=page.getByRole("region",{name:"Vista previa integral"});
 await fullPreview.waitFor();
 assert.equal(await fullPreview.locator("[data-template]").getAttribute("data-template"),"classic");
 await fullPreview.getByLabel("Plantilla de previsualización").selectOption("modern");
 assert.equal(await fullPreview.locator("[data-template]").getAttribute("data-template"),"modern");
 await fullPreview.getByRole("heading",{name:"Pregunta 1 de 2",exact:true}).waitFor();
 await fullPreview.getByRole("button",{name:"Siguiente",exact:true}).click();
 await fullPreview.getByRole("heading",{name:"Pregunta 2 de 2",exact:true}).waitFor();
 await fullPreview.getByRole("button",{name:"Volver al constructor"}).click();
 assert.equal(await page.getByLabel("Título",{exact:true}).inputValue(),"Modelo de prueba");
 await page.getByRole("button",{name:"Añadir unidad",exact:true}).click();
 const unitNav=page.getByRole("navigation",{name:"Navegación por unidades"});
 await unitNav.getByRole("button",{name:/^2\./}).waitFor();
 assert.equal(await page.locator(".builder-unit-editor:visible").count(),1);
 await unitNav.getByRole("button",{name:/^1\./}).click();
 assert.equal(await page.locator(".builder-unit-editor:visible").count(),1);
 await unitNav.getByRole("button",{name:/^2\./}).click();
 page.once("dialog",dialog=>dialog.accept());
 await page.getByRole("button",{name:"Eliminar unidad",exact:true}).click();
 assert.equal(await unitNav.getByRole("button").count(),1);
 console.log("Focused unit navigation and complete exam preview passed (mock API)");
 await page.getByRole("button",{name:"Crear pregunta para esta unidad",exact:true}).click();
 const inline=page.locator(".builder-inline-question");
 await inline.getByLabel("Título",{exact:true}).fill("Pregunta integrada CI");
 await inline.getByLabel("Enunciado",{exact:true}).fill("Pregunta de respuesta escrita");
 await inline.getByLabel("Tipo",{exact:true}).selectOption("open_text");
 await inline.getByRole("button",{name:"Nueva rúbrica rápida",exact:true}).click();
 const quick=inline.getByRole("group",{name:"Crear rúbrica sin salir de la pregunta"});
 const saveQuick=quick.getByRole("button",{name:"Guardar y vincular rúbrica"});
 assert.equal(await saveQuick.isDisabled(),true);
 await quick.getByLabel("Título de la rúbrica",{exact:true}).fill("Rúbrica integrada CI");
 await quick.getByLabel("Criterio de corrección",{exact:true}).fill("Precisión");
 for(let i=0;i<3;i++)await quick.getByLabel("Descriptor",{exact:true}).nth(i).fill("Descriptor sintético "+i);
 await quick.getByLabel("Puntos",{exact:true}).nth(2).fill("1");
 assert.equal(await saveQuick.isDisabled(),true);
 await quick.getByLabel("Puntos",{exact:true}).nth(2).fill("3");
 await quick.getByRole("button",{name:"Añadir nivel",exact:true}).click();
 assert.equal(await quick.getByLabel("Descriptor",{exact:true}).count(),4);
 await quick.getByRole("button",{name:"Quitar nivel",exact:true}).last().click();
 await saveQuick.click();
 await inline.getByText("Rúbrica creada y vinculada. Guarde la pregunta para conservar la asociación.",{exact:true}).waitFor();
 assert.equal(await inline.getByLabel("Rúbrica",{exact:true}).inputValue(),"189");
 assert.deepEqual(quickRubric.content.criteria[0].levels.map(l=>l.points),["0","1","3"]);
 console.log("Quick rubric creation, increasing score validation and attachment passed (mock API)");

 await inline.getByRole("button",{name:"Guardar borrador",exact:true}).click();
 await inline.waitFor({state:"detached"});
 const created=page.locator(".builder-question-list>li").filter({hasText:"Pregunta integrada CI"});
 await created.waitFor();
 assert.equal(inlineQuestion.subject_id,1);
 assert.equal(inlineQuestion.rubric_version_id,189);
 await created.getByRole("button",{name:"Editar pregunta",exact:true}).click();
 await inline.getByLabel("Enunciado",{exact:true}).fill("Enunciado revisado CI");
 await inline.getByRole("button",{name:"Guardar borrador",exact:true}).click();
 await inline.waitFor({state:"detached"});
 assert.equal(inlineRevision.expected_version,1);
 assert.equal(inlineRevision.prompt,"Enunciado revisado CI");
 assert.equal(inlineQuestion.prompt,"Pregunta de respuesta escrita");
 await created.getByRole("button",{name:"Quitar",exact:true}).click();
 console.log("Inline question creation and revision passed (mock API)");

 const unitCoverage=page.locator("details").filter({has:page.locator("summary").getByText("Cobertura curricular de la unidad",{exact:true})});
 const examCoverage=page.locator("details").filter({has:page.locator("summary").getByText("Cobertura curricular del examen",{exact:true})});
 for(const panel of [unitCoverage,examCoverage]){
  await panel.locator("summary").click();
  await panel.getByText("2 preguntas seleccionadas · 2 con clasificación avanzada · 0 sin clasificación avanzada · 0 pendientes de recuperar.",{exact:true}).waitFor();
  await panel.getByText("Competencias específicas (2): CE1 · CE2",{exact:true}).waitFor();
  await panel.getByText("Advertencia: perfiles curriculares diferentes.",{exact:true}).waitFor();
  await panel.getByText("Dificultad: básica 0 · intermedia 0 · avanzada 1 · no determinada 1.",{exact:true}).waitFor();
 }
 await page.getByRole("button",{name:"Quitar",exact:true}).last().click();
 await examCoverage.getByText("1 preguntas seleccionadas · 1 con clasificación avanzada · 0 sin clasificación avanzada · 0 pendientes de recuperar.",{exact:true}).waitFor();
 assert.equal(await examCoverage.getByText("Advertencia: perfiles curriculares diferentes.",{exact:true}).count(),0);
 await page.locator("article").filter({has:page.getByText(questions[1].content.title,{exact:true})}).getByRole("button",{name:"Añadir a unidad",exact:true}).click();
 await examCoverage.getByText("2 preguntas seleccionadas · 2 con clasificación avanzada · 0 sin clasificación avanzada · 0 pendientes de recuperar.",{exact:true}).waitFor();
 console.log("Curricular coverage counts, mixed profiles and unknown difficulty passed (mock API)");
 const balance=page.locator("details").filter({has:page.locator("summary").getByText("Equilibrio metodológico del examen",{exact:true})});
 await balance.locator("summary").click();
 await balance.getByText("Modalidad: Simulación fiel · 30 minutos · 2 preguntas · 1 unidades.",{exact:true}).waitFor();
 await balance.getByText("Respuesta abierta: 2 (100.0 %)",{exact:true}).waitFor();
 await balance.getByText("Todas las preguntas recuperadas tienen la misma tipología.",{exact:false}).waitFor();
 await balance.getByText("Tiempo medio aritmético: 15.00 min/pregunta",{exact:false}).waitFor();
 await minutes.selectOption("60");
 await balance.getByText("Tiempo medio aritmético: 30.00 min/pregunta",{exact:false}).waitFor();
 await minutes.selectOption("30");
 await page.getByRole("button",{name:"Quitar",exact:true}).last().click();
 await balance.getByText("Respuesta abierta: 1 (100.0 %)",{exact:true}).waitFor();
 assert.equal(await balance.getByText("Todas las preguntas recuperadas tienen la misma tipología.",{exact:false}).count(),0);
 await page.locator("article").filter({has:page.getByText(questions[1].content.title,{exact:true})}).getByRole("button",{name:"Añadir a unidad",exact:true}).click();
 await balance.getByText("Respuesta abierta: 2 (100.0 %)",{exact:true}).waitFor();
 console.log("Methodological balance, duration and dynamic counts passed (mock API)");
 const scores=page.locator("details").filter({has:page.locator("summary").getByText("Distribución de puntuaciones",{exact:true})});
 await scores.locator("summary").click();
 await scores.getByText("Puntuación máxima global: 6.00 puntos.",{exact:true}).waitFor();
 await scores.getByText("open_text: 6.00 puntos",{exact:true}).waitFor();

 await page.getByRole("button",{name:"Añadir rúbrica agrupada"}).click();
 await page.getByRole("combobox",{name:/^Rúbrica/}).selectOption("10");
 await page.getByRole("checkbox",{name:"Pregunta escrita 1",exact:true}).check();
 await page.getByRole("checkbox",{name:"Pregunta escrita 2",exact:true}).check();
 assert.equal(await page.getByRole("button",{name:"Quitar",exact:true}).first().isDisabled(),true);
 await balance.getByText("Preguntas de respuesta escrita: 2 · Unidades con escucha: 0 · Bloques de rúbrica: 1 · Versiones pendientes: 0.",{exact:true}).waitFor();
 await scores.getByText("Puntuación máxima global: 3.00 puntos.",{exact:true}).waitFor();
 await scores.getByText("Rúbricas agrupadas: 3.00 puntos",{exact:true}).waitFor();
 assert.equal(await scores.getByText("open_text: 6.00 puntos",{exact:true}).count(),0);
 await page.getByRole("button",{name:"Guardar modelo completo"}).click();
 await page.getByText("Modelo guardado: versión 99",{exact:false}).waitFor();
 assert.deepEqual(saved.units[0].question_version_ids,[1,2]);
 assert.deepEqual(saved.units[0].grouped_rubrics[0].question_version_ids,[1,2]);
 assert.equal(saved.units[0].grouped_rubrics[0].rubric_version_id,10);
 assert.equal(saved.evaluation.mode,"faithful");
 assert.equal(saved.evaluation.duration_minutes,30);
 assert.deepEqual(saved.evaluation.warning_minutes,[10,5,1]);
 await profileSelect.selectOption("702");
 await page.getByRole("button",{name:"Guardar modelo completo"}).click();
 await page.getByText("Modelo guardado: versión 99",{exact:false}).waitFor();
 assert.equal(saved.evaluation.profile_version_id,702);
 assert.equal(saved.evaluation.duration_minutes,45);
 assert.equal(saved.evaluation.mode,"training");
 assert.deepEqual(saved.evaluation.warning_minutes,[5,1]);
 assert.equal(saved.evaluation.show_timer,true);
 await profileSelect.selectOption("0");
 await modality.selectOption("faithful");
 await minutes.selectOption("30");
 console.log("Approved profile selection and policy payload passed (mock API)");

 assert.deepEqual(failures,[]);
 console.log("Grouped builder browser test passed (mock API)");
 await page.getByRole("button",{name:"Mis borradores"}).click();
 const draftDialog=page.getByRole("dialog",{name:"Mis borradores"});
 await draftDialog.waitFor();
 for(const [width,height] of [[1366,768],[1920,1080],[390,844]]){
  await page.setViewportSize({width,height});
  assert.ok(await draftDialog.evaluate(el=>el.scrollWidth<=el.clientWidth+1&&el.getBoundingClientRect().height<=innerHeight));
 }
 await page.keyboard.press("Escape");
 await draftDialog.waitFor({state:"hidden"});
 await page.setViewportSize({width:1280,height:720});
 await page.getByRole("button",{name:"Mis borradores"}).click();
 page.once("dialog",dialog=>dialog.accept());
 await page.locator("article").filter({has:page.getByText("Borrador histórico",{exact:true})}).getByRole("button",{name:"Abrir",exact:true}).click();
 await page.getByRole("checkbox",{name:"Pregunta histórica 1",exact:true}).waitFor();
 await page.getByRole("checkbox",{name:"Pregunta histórica 2",exact:true}).waitFor();
 await page.getByText("1 unidades · 2 preguntas · 6.00 puntos máximos · 1 bloques conjuntos",{exact:true}).waitFor();
 assert.equal(await page.getByRole("combobox",{name:/^Rúbrica/}).inputValue(),"9");
 assert.equal(await minutes.inputValue(),"60");
 assert.ok(historicalReads>=2&&rubricReads>=1);
 assert.match(await balance.textContent(),/60 minutos · 2 preguntas · 1 unidades/);
 assert.match(await scores.textContent(),/Puntuación máxima global: 6.00 puntos/);
 assert.match(await scores.textContent(),/Rúbricas agrupadas: 6.00 puntos/);
 assert.match(await balance.textContent(),/Bloques de rúbrica: 1 · Versiones pendientes: 0/);
 assert.match(await examCoverage.textContent(),/2 preguntas seleccionadas · 0 con clasificación avanzada · 2 sin clasificación avanzada · 0 pendientes de recuperar/);
 assert.match(await examCoverage.textContent(),/no determinada 2/);
 await page.getByRole("button",{name:"Guardar modelo completo"}).click();
 await page.getByText("Modelo guardado: versión 99",{exact:false}).waitFor();
 assert.deepEqual(saved.units[0].question_version_ids,[101,102]);
 assert.equal(saved.units[0].grouped_rubrics[0].rubric_version_id,9);
 assert.equal(saved.evaluation.duration_minutes,60);
 assert.deepEqual(failures,[]);
 console.log("Historical question and rubric browser test passed (mock API)");
 await page.getByRole("navigation",{name:"Herramientas de gestión"}).getByRole("button",{name:"Bibliotecas",exact:true}).click();
 await page.getByRole("button",{name:"Biblioteca de rúbricas",exact:true}).click();
 await page.getByRole("heading",{name:"Biblioteca de rúbricas",exact:true}).waitFor();
 await page.getByRole("button",{name:"Nueva rúbrica",exact:true}).click();
 await page.getByRole("combobox",{name:/^Materia/}).selectOption("1");
 await page.getByLabel("Título",{exact:true}).fill("Rúbrica codificada CI");
 const rubricCodes=page.getByLabel("Código cualitativo (opcional)",{exact:true});
 await rubricCodes.nth(0).fill("N0");
 await rubricCodes.nth(1).fill("N1");
 await page.getByRole("button",{name:"Guardar nueva versión",exact:true}).click();
 await page.getByText("Versión guardada",{exact:true}).waitFor();
 assert.deepEqual(savedRubric.criteria[0].levels.map(l=>l.response_code),["N0","N1"]);
 await page.getByRole("navigation",{name:"Herramientas de gestión"}).getByRole("button",{name:"Bibliotecas",exact:true}).click();
 await page.getByRole("button",{name:"Banco de preguntas",exact:true}).click();
 await page.getByRole("button",{name:"Nueva pregunta",exact:true}).click();
 const identification=page.getByRole("group",{name:"Identificación",exact:true});
 await identification.getByRole("combobox",{name:/^Materia/}).selectOption("1");
 await identification.getByLabel("Título",{exact:true}).fill("Pregunta codificada CI");
 await identification.getByRole("combobox",{name:/^Tipo/}).selectOption("open_text");
 await page.getByLabel("Enunciado",{exact:true}).fill("Respuesta sintética");
 await page.getByRole("combobox",{name:/^Rúbrica/}).selectOption("10");
 const coding=page.locator("details").filter({has:page.locator("summary").getByText("Codificación cualitativa por ítem (opcional)",{exact:true})});
 await coding.locator("summary").click();
 await coding.getByRole("checkbox",{name:"Configurar códigos de respuesta"}).check();
 await coding.getByLabel("Correcta",{exact:true}).fill("2");
 await coding.getByLabel("Incorrecta",{exact:true}).fill("0");
 await coding.getByLabel("En blanco",{exact:true}).fill("9");
 await coding.getByLabel("Parcial (opcional)",{exact:true}).fill("1");
 await coding.getByLabel("Referencia de codificación",{exact:true}).fill("Guía sintética CI");
 await page.getByRole("button",{name:"Guardar borrador",exact:true}).click();
 await page.getByText("Pregunta guardada como nueva versión en borrador",{exact:true}).waitFor();
 assert.deepEqual(savedQuestion.response_coding,{correct:"2",incorrect:"0",omitted:"9",partial:"1",reference:"Guía sintética CI"});
 assert.deepEqual(failures,[]);
 console.log("Question and rubric coding editor payloads passed (mock API)");
 // A separate browser context models an assigned corrector, not a manager.
 const correction=await browser.newPage({viewport:{width:390,height:844}});
 correction.on("pageerror",e=>failures.push(e.message));
 let revision=0,levels=null,score=null,conflict=false,writes=0;
 const detailPath="/api/teacher/convocations/41/grouped-correction/1/u1-g1";
 const resultPath="/api/teacher/convocations/41/correction";
 const criterion=(title)=>({title,levels:[{label:"Inicial",descriptor:"Insuficiente",points:"0"},{label:"Completo",descriptor:"Adecuado",points:"3"}]});
 await correction.route("**/api/**",async route=>{
  const path=new URL(route.request().url()).pathname;
  const method=route.request().method();
  let data;
  if(path==="/api/health")data={database:"postgresql"};
  else if(path==="/api/spaces")data={spaces:[{id:"corrector",name:"Corrector",description:"Docente"}]};
  else if(path==="/api/teacher/me")data={id:2,idea_id:"ci_corrector",roles:["corrector"]};
  else if(path==="/api/teacher/spaces/corrector")data={message:"Corrector"};
  else if(path==="/api/teacher/correction/convocations")data={convocations:[{id:41,correction_state:"not_started",title:"Convocatoria sintética",group_name:"2 ESO",subject_name:"Francés"}]};
  else if(path===resultPath)data={corrected:true,corrector_ids:[2],participants:[{position:1,submitted:true,finish_reason:"submitted",items:[],grouped_items:[{group_id:"u1-g1",title:"Bloque escrito",question_ids:["q1","q2"],status:score===null?"pending":"partial",score,max_score:6,manual:true,criterion_codes:levels? [{criterion_index:0,title:"Adecuación",level_index:1,label:"Completo",response_code:"C1"},{criterion_index:1,title:"Claridad",level_index:0,label:"Inicial",response_code:"=2+2"}]:[]}],score,max_score:6}]};
  else if(path===detailPath&&method==="GET")data={title:"Bloque escrito",status:score===null?"pending":"partial",responses:[{question_id:"q1",prompt:"Primera pregunta",stimulus_text:"Texto sintético",answer:"Respuesta de prueba"},{question_id:"q2",prompt:"Segunda pregunta",stimulus_text:"",answer:""}],rubric:{title:"Rúbrica sintética",criteria:[criterion("Adecuación"),criterion("Claridad")]},levels,revision,max_score:6,score};
  else if(path===detailPath&&method==="PUT"){
   const body=route.request().postDataJSON();
   if(conflict||body.expected_revision!==revision){await route.fulfill({status:409,json:{detail:"Otra corrección ha modificado el grupo"}});return;}
   assert.deepEqual(body.levels,[1,0]);
   levels=body.levels;score=3;revision++;writes++;data={score,max_score:6,revision,status:"partial"};
  }else{await route.fulfill({status:404,json:{detail:"Ruta sintética no prevista"}});return;}
  await route.fulfill({json:data});
 });
 await correction.goto(process.env.BROWSER_BASE_URL||"http://127.0.0.1:8080");
 await correction.getByRole("button",{name:"Acceso docente"}).click();
 await correction.getByRole("button",{name:"Por corregir 1"}).click();
 await correction.getByRole("button",{name:"Abrir corrección",exact:true}).waitFor();
 await correction.getByRole("button",{name:"Volver al escritorio"}).click();
 await correction.locator("article").filter({has:correction.getByRole("heading",{name:"Corrector",exact:true})}).getByRole("button",{name:"Abrir Corrector",exact:true}).click();
 await correction.getByRole("button",{name:"Abrir corrección",exact:true}).click();
 await correction.getByRole("button",{name:"Ver ítems"}).click();
 await correction.getByRole("button",{name:"Corregir bloque conjunto"}).click();
 await correction.getByText("Respuesta de prueba",{exact:true}).waitFor();
 await correction.getByText("Sin respuesta",{exact:true}).waitFor();
 const save=correction.getByRole("button",{name:"Guardar corrección conjunta"});
 assert.equal(await save.isDisabled(),true);
 await correction.getByRole("group",{name:"Adecuación",exact:true}).getByRole("radio",{name:/Completo/}).check();
 assert.equal(await save.isDisabled(),true);
 await correction.getByRole("group",{name:"Claridad",exact:true}).getByRole("radio",{name:/Inicial/}).check();
 await save.click();
 await correction.getByText("Corrección conjunta guardada",{exact:true}).waitFor();
 await correction.getByText("[Adecuación: C1 (Completo)]",{exact:true}).waitFor();
 await correction.getByText("[Claridad: =2+2 (Inicial)]",{exact:true}).waitFor();
 await correction.getByText("Puntuación guardada: 3 / 6",{exact:true}).waitFor();
 assert.equal(writes,1);
 const downloadPromise=correction.waitForEvent("download");
 await correction.getByRole("button",{name:"Descargar códigos CSV",exact:true}).click();
 const download=await downloadPromise;
 assert.equal(download.suggestedFilename(),"SIM-41-codificacion.csv");
 const csv=await readFile(await download.path(),"utf8");
 assert.equal(csv.charCodeAt(0),0xFEFF);
 const rows=csv.slice(1).split("\r\n");
 assert.equal(rows.length,4);
 assert.equal(rows[0].split(";").length,13);
 assert.equal(rows[1],'"41";"1";"Bloque";"u1-g1";"";"partial";"3";"6";"";"";"";"";""');
 assert.ok(rows[2].endsWith(';"Adecuación";"Completo";"C1"'));
 assert.ok(rows[3].endsWith(';"Claridad";"Inicial";"\'=2+2"'));
 assert.ok(!csv.includes("Respuesta de prueba")&&!csv.includes("ci_corrector"));
 console.log("CSV download, columns, criterion codes and formula protection passed (mock API)");
 conflict=true;
 assert.equal(await save.isDisabled(),true);
 await correction.getByRole("group",{name:"Claridad",exact:true}).getByRole("radio",{name:/Completo/}).check();
 await save.click();
 await correction.getByText("Otra corrección ha modificado el grupo",{exact:true}).waitFor();
 assert.equal(writes,1);
 assert.deepEqual(failures,[]);
 await correction.close();
 console.log("Grouped correction browser test passed (mock API)");
 // Individual AI assistant: explicit privacy confirmation and separate review.
 const aiPage=await browser.newPage({viewport:{width:390,height:844}});
 aiPage.on("pageerror",e=>failures.push(e.message));
 const basePath="/api/teacher/convocations/42/correction";
 const itemPath=basePath+"/1/q1";
 const proposalPath=itemPath+"/ai-proposals";
 let aiRevision=0,aiLevels=null,aiScore=null,aiPosts=0,aiReviews=0;
 const proposals=[];
 const criteria=[{title:"Adecuación",levels:[{label:"Inicial",descriptor:"Insuficiente",points:"0"},{label:"Completo",descriptor:"Adecuado",points:"3"}]},{title:"Claridad",levels:[{label:"Inicial",descriptor:"Insuficiente",points:"0"},{label:"Completo",descriptor:"Claro",points:"2"}]}];
 await aiPage.route("**/api/**",async route=>{
  const path=new URL(route.request().url()).pathname,method=route.request().method();
  let data;
  if(path==="/api/health")data={database:"postgresql"};
  else if(path==="/api/spaces")data={spaces:[{id:"corrector",name:"Corrector",description:"Docente"}]};
  else if(path==="/api/teacher/me")data={id:2,idea_id:"ci_corrector",roles:["corrector"]};
  else if(path==="/api/teacher/spaces/corrector")data={message:"Corrector"};
  else if(path==="/api/teacher/correction/convocations")data={convocations:[{id:42,correction_state:"pending",title:"Convocatoria IA sintética",group_name:"2 ESO",subject_name:"Lengua"}]};
  else if(path===basePath)data={corrected:true,corrector_ids:[2],participants:[{position:1,submitted:true,finish_reason:"voluntary",items:[{question_id:"q1",status:aiScore===null?"pending":"partial",score:aiScore,max_score:5,manual:true}],score:aiScore,max_score:5}]};
  else if(path===itemPath)data={max_score:5,prompt:"Explica dos ventajas",answer:"Respuesta original sintética",rubric:{title:"Rúbrica IA",criteria},levels:aiLevels,revision:aiRevision};
  else if(path===proposalPath+"/configuration")data={enabled:true,models:["ci-fake"],draft_only:true};
  else if(path===proposalPath&&method==="POST"){
   const b=route.request().postDataJSON();assert.deepEqual(b,{model:"ci-fake",reviewed_answer:"Texto revisado sintético",privacy_reviewed:true,expected_revision:aiRevision});
   aiPosts++;data={id:aiPosts,source_revision:aiRevision,model:b.model,levels:[1,0],justification:"Propuesta sintética",suggested_score:3,max_score:5,state:"pending"};proposals.unshift(data);
  }else if(path===proposalPath)data={proposals};
  else if(path===proposalPath+"/1/review"&&method==="PUT"){
   assert.deepEqual(route.request().postDataJSON(),{decision:"accepted",expected_revision:0});
   aiReviews++;aiRevision++;aiLevels=[1,0];aiScore=3;proposals[0].state="accepted";data={id:1,state:"accepted",score:3,revision:1};
  }else data={};
  await route.fulfill({json:data});
 });
 await aiPage.goto(process.env.BROWSER_BASE_URL||"http://127.0.0.1:8080");
 await aiPage.getByRole("button",{name:"Acceso docente"}).click();
 await aiPage.getByRole("button",{name:"Por corregir 1"}).waitFor();
 await aiPage.locator("article").filter({has:aiPage.getByRole("heading",{name:"Corrector",exact:true})}).getByRole("button",{name:"Abrir Corrector",exact:true}).click();
 await aiPage.getByRole("button",{name:"Abrir corrección",exact:true}).click();
 await aiPage.getByRole("button",{name:"Ver ítems"}).click();
 await aiPage.getByRole("button",{name:"Corregir con rúbrica"}).click();
 await aiPage.getByText("Beta · En pruebas",{exact:true}).waitFor();
 const generate=aiPage.getByRole("button",{name:"Generar propuesta de IA"});
 await generate.waitFor();
 assert.equal(await generate.isDisabled(),true);
 const reviewed=aiPage.getByLabel("Texto revisado y desidentificado");
 assert.equal(await reviewed.inputValue(),"");
 await reviewed.fill("Texto revisado sintético");
 assert.equal(await generate.isDisabled(),true);
 await aiPage.getByRole("checkbox",{name:/He comprobado/}).check();
 await generate.click();
 await aiPage.getByText("Propuesta generada; no se ha cambiado la puntuación.",{exact:true}).waitFor();
 assert.equal(aiPosts,1);assert.equal(aiScore,null);assert.equal(aiReviews,0);
 const acceptProposal=aiPage.getByRole("button",{name:"Aceptar propuesta",exact:true});
 assert.equal(await acceptProposal.isDisabled(),true);
 await aiPage.getByRole("checkbox",{name:/He revisado la respuesta/}).check();
 aiPage.once("dialog",async dialog=>{assert.match(dialog.message(),/decisión docente/);await dialog.accept()});
 await acceptProposal.click();
 await aiPage.getByText("Decisión registrada.",{exact:true}).waitFor();
 assert.equal(aiReviews,1);assert.equal(aiScore,3);
 await aiPage.getByText("Propuesta 1 · Aceptada",{exact:true}).waitFor();
 assert.equal(await aiPage.getByRole("button",{name:"Aceptar propuesta",exact:true}).count(),0);
 await aiPage.close();
 console.log("Individual AI correction privacy and review browser test passed (mock API)");


 // Real Chromium reload with a fixed server deadline and a synthetic API.
 for(const template of ["modern","classic"]){
 const student=await browser.newPage({ignoreHTTPSErrors:true});
 student.on("pageerror",e=>failures.push(e.message));
 const deadline=Date.now()+1800000;
 let examReads=0;
 let studentAnswers={},studentSubmitted=false,studentAuthenticated=false,studentWrites=0;
 let failNextSave=false;
 await student.route("**/api/**",async route=>{
  const path=new URL(route.request().url()).pathname;
  let data;
  if(path==="/api/health")data={database:"postgresql"};
  else if(path==="/api/spaces")data={spaces:[{id:"student",name:"Alumnado",description:"Simulacro"}]};
  else if(path==="/api/public/identity")data={center_name:"Centro sintético",official_assessment:false,version:"0.1.0-dev"};
  else if(path==="/api/student/me"&&!studentAuthenticated){await route.fulfill({status:401,json:{detail:"Sin sesión"}});return;}
  else if(path==="/api/student/login"){studentAuthenticated=true;data={};}
  else if(path==="/api/student/me")data={visual_template:template,center_name:"Centro sintético",purpose:"technical",individual_start:true,title:"Prueba temporal",part:"Parte 1",expires_at:new Date(deadline).toISOString(),position:1,duration_minutes:30};
  else if(path==="/api/student/exam"){examReads++;data={presentation:{layout:template==="classic"?"stacked":"columns",density:template==="classic"?"compact":"comfortable",palette:template==="classic"?"high_contrast":"blue"},stimulus:{text:"Texto sintético"},questions:[{id:"q1",type:"open_text",prompt:"Pregunta",options:[]},{id:"q2",type:"single_choice",prompt:"Segunda pregunta",options:["A","B"]}],answers:studentAnswers,submitted:studentSubmitted,server_now:new Date().toISOString()};}
  else if(path.startsWith("/api/student/answers/")&&route.request().method()==="PUT"){if(failNextSave){failNextSave=false;await route.fulfill({status:503,json:{detail:"Conexion temporalmente no disponible"}});return;}studentAnswers[path.split("/").at(-1)]=route.request().postDataJSON();studentWrites++;data={};}
  else if(path==="/api/student/submit"){studentSubmitted=true;data={submitted:true};}
  else if(path==="/api/student/heartbeat")data={expires_at:new Date(deadline).toISOString(),duration_minutes:30,server_now:new Date().toISOString()};
  else data={};
  await route.fulfill({json:data});
 });
 const base=process.env.STUDENT_BROWSER_BASE_URL||"https://localhost:8444";
 async function openStudent(){
  const timer=student.getByRole("timer");
  await timer.waitFor();
  await student.waitForFunction(()=>document.querySelector('[role="timer"]')?.textContent!=="00:00");
  return timer;
 }
 const toSeconds=s=>{const [m,n]=s.split(":").map(Number);return m*60+n;};
 if(template==="modern"){
  const privateRequests=[];
  const track=r=>{if(new URL(r.url()).pathname.startsWith("/api/student/"))privateRequests.push(r.method())};
  student.on("request",track);
  await student.goto(new URL("/?comprobar=1",base).href);
  const check=student.locator(".station-check");
  await check.getByText("Servidor accesible",{exact:true}).waitFor();
  assert.equal(await student.locator("form").count(),0);
  await check.getByLabel("Escribe PRUEBA").fill("prueba");
  await check.getByLabel("Puedo leer el texto",{exact:false}).check();
  const heard=check.getByLabel("He escuchado los dos tonos.");
  assert.equal(await heard.isEnabled(),false);
  await check.getByRole("button",{name:"Reproducir tono de prueba"}).click();
  await check.getByText(/Si falta algún tono/).waitFor();
  await heard.check();
  const banner=check.locator(".check-result");
  await banner.getByText("Puesto listo").waitFor();
  await check.getByRole("button",{name:"Necesito ayuda"}).click();
  await banner.getByText("Necesito ayuda").waitFor();
  await check.getByRole("button",{name:"Ya tengo ayuda"}).click();
  await student.evaluate(()=>window.dispatchEvent(new Event("offline")));
  await banner.getByText("Necesito ayuda").waitFor();
  await check.getByRole("button",{name:"Comprobar conexión"}).click();
  await banner.getByText("Puesto listo").waitFor();
  for(const width of [390,1366]){
   await student.setViewportSize({width,height:768});
   assert.ok(await student.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  assert.deepEqual(privateRequests,[]);
  assert.equal(examReads,0);
  assert.equal(studentWrites,0);
  student.off("request",track);
  await check.getByRole("link",{name:/Ir al acceso/}).click();
  await student.locator(".student-access").waitFor();
  console.log("Station audio, help, connectivity, keyboard, viewport and no exam access passed");
 }
 await student.goto(base);
 assert.equal(await student.getByRole("button",{name:"Abrir administración"}).count(),0);
 const preflight=student.locator(".student-preflight");
 await preflight.locator("summary").click();
 await preflight.getByRole("button",{name:"Comprobar conexión"}).click();
 await preflight.getByText("Servidor accesible",{exact:true}).waitFor();
 await preflight.getByLabel("Escribe PRUEBA").fill("PRUEBA");
 await preflight.getByText("Teclado comprobado",{exact:true}).waitFor();
 assert.equal(examReads,0);
 await student.locator(".student-identity").getByText("Centro sintético",{exact:true}).waitFor();
 await student.getByLabel("Convocatoria",{exact:true}).fill("SIM-1");
 await student.getByLabel("Usuario ficticio").fill("SIM1-01");
 await student.getByLabel("Contraseña de la tarjeta").fill("synthetic-ci-card-123");
 await student.getByRole("button",{name:"Acceder a la prueba",exact:true}).click();
 let timer=student.getByRole("timer");
 await timer.waitFor();
 await student.waitForFunction(()=>document.querySelector('[role="timer"]')?.textContent!=="00:00");
 assert.equal(await student.locator(".student-space").getAttribute("data-template"),template);
 assert.equal(await student.locator(".student-space").getAttribute("data-layout"),template==="classic"?"stacked":"columns");
 assert.equal(await student.locator(".student-space").getAttribute("data-density"),template==="classic"?"compact":"comfortable");
 assert.equal(await student.locator(".student-space").getAttribute("data-palette"),template==="classic"?"high_contrast":"blue");
 assert.equal(await student.locator(".classic-clock").count(),template==="classic"?1:0);
 const initial=toSeconds(await timer.innerText());
 assert.ok(initial<=1800&&initial>=1790);
 await student.waitForFunction(first=>{const t=document.querySelector('[role="timer"]')?.textContent||"00:00";const [m,s]=t.split(":").map(Number);return m*60+s<=first-3;},initial);
 const beforeReload=toSeconds(await timer.innerText());
 await student.reload();
 timer=await openStudent();
 const afterReload=toSeconds(await timer.innerText());
 assert.ok(afterReload<=beforeReload&&afterReload>=beforeReload-15);
 assert.ok(examReads>=2);
 assert.deepEqual(failures,[]);
 await student.getByRole("button",{name:"Ir a las preguntas"}).click();
 await student.getByLabel("Respuesta escrita").fill("Respuesta sintética");
 assert.equal(await student.getByRole("button",{name:"Siguiente",exact:true}).isDisabled(),true);
 assert.equal(await student.getByRole("button",{name:"Entregar prueba",exact:true}).isDisabled(),true);
 assert.equal(await student.getByRole("button",{name:"Volver al inicio"}).count(),0);
 assert.equal(await student.getByLabel("Respuesta escrita").inputValue(),"Respuesta sintética");
 // A rejected write must preserve the draft and keep navigation blocked.
 failNextSave=true;
 await student.getByRole("button",{name:"Guardar respuesta escrita"}).click();
 await student.getByText("Conexion temporalmente no disponible",{exact:true}).waitFor();
 assert.equal(await student.getByLabel("Respuesta escrita").inputValue(),"Respuesta sintética");
 assert.equal(studentWrites,0);
 assert.equal(await student.getByRole("button",{name:"Siguiente",exact:true}).isDisabled(),true);
 assert.equal(await student.getByRole("button",{name:"Entregar prueba",exact:true}).isDisabled(),true);
 await student.getByRole("button",{name:"Guardar respuesta escrita"}).click();
 await student.getByRole("button",{name:"Pregunta 1, respondida",exact:true}).waitFor({state:"visible"});
 await student.getByRole("button",{name:"Marcar para revisión"}).click();
 await student.getByRole("button",{name:"Pregunta 1, respondida, marcada para revisión",exact:true}).waitFor();
 assert.equal(studentWrites,2);
 // Automatic saving: wait for the real debounced write rather than sleeping.
 await student.getByLabel("Respuesta escrita").fill("Respuesta guardada automáticamente");
 await student.waitForFunction(()=>document.querySelector("textarea")?.value==="Respuesta guardada automáticamente");
 await student.getByText("Sin cambios pendientes",{exact:false}).waitFor();
 assert.equal(studentAnswers.q1.text,"Respuesta guardada automáticamente");
 assert.equal(studentWrites,3);
 // A rejected automatic write retains the draft; an online event retries it.
 failNextSave=true;
 await student.getByLabel("Respuesta escrita").fill("Respuesta recuperada tras reconexión");
 await student.getByText("No se pudo guardar automáticamente.",{exact:false}).waitFor();
 assert.equal(await student.getByLabel("Respuesta escrita").inputValue(),"Respuesta recuperada tras reconexión");
 assert.equal(studentAnswers.q1.text,"Respuesta guardada automáticamente");
 assert.equal(studentWrites,3);
 await student.evaluate(()=>window.dispatchEvent(new Event("online")));
 await student.getByText("Sin cambios pendientes",{exact:false}).waitFor();
 assert.equal(studentAnswers.q1.text,"Respuesta recuperada tras reconexión");
 assert.equal(studentWrites,4);
 await student.reload();
 timer=await openStudent();
 await student.getByRole("button",{name:"Ir a las preguntas"}).click();
 assert.equal(await student.getByLabel("Respuesta escrita").inputValue(),"Respuesta recuperada tras reconexión");
 await student.getByRole("button",{name:"Pregunta 1, respondida, marcada para revisión",exact:true}).waitFor();
 if(template==="classic"){
  const stats=student.locator(".classic-statistics");
  await stats.getByText("Contestadas: 1/2",{exact:true}).waitFor();
  await stats.getByText("Pendientes de revisar: 1/2",{exact:true}).waitFor();
  await stats.locator("summary").click();
  assert.equal(await stats.getByRole("button",{name:"Revisar marcadas"}).isVisible(),false);
  await stats.locator("summary").click();
  await student.locator(".classic-clock summary").click();
  assert.equal(await timer.isVisible(),false);
  await student.locator(".classic-clock summary").click();
  await timer.waitFor();
 }
 for(const [width,height] of [[1920,1080],[1366,768],[768,1024],[390,844]]){
  await student.setViewportSize({width,height});
  for(const theme of ["dark","light"]){
   await student.evaluate(t=>{document.documentElement.dataset.theme=t},theme);
   assert.ok(await student.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+2));
   const columns=await student.locator(".student-workspace").evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(" ").length);
   assert.equal(columns,width<=760||template==="classic"?1:2);
  }
 }
 // Exercise all CSS combinations independently of API mapping, then restore the assigned presentation.
 const space=student.locator(".student-space");
 const assigned=await space.evaluate(el=>({layout:el.dataset.layout,density:el.dataset.density,palette:el.dataset.palette}));
 await student.setViewportSize({width:1366,height:768});
 for(const layout of ["columns","stacked"])for(const density of ["comfortable","compact"])for(const palette of ["neutral","blue","high_contrast"]){
  await space.evaluate((el,p)=>Object.assign(el.dataset,p),{layout,density,palette});
  for(const theme of ["light","dark"]){
   await student.evaluate(t=>{document.documentElement.dataset.theme=t},theme);
   assert.equal(await student.locator(".student-workspace").evaluate(el=>getComputedStyle(el).gridTemplateColumns.split(" ").length),layout==="stacked"?1:2);
   if(density==="compact")assert.equal(await student.locator(".student-question").evaluate(el=>getComputedStyle(el).paddingTop),"12px");
   if(palette==="high_contrast")assert.equal(await student.locator(".student-identity").evaluate(el=>getComputedStyle(el).backgroundColor),"rgb(17, 17, 17)");
   assert.ok(await student.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+2));
  }
 }
 await space.evaluate((el,p)=>Object.assign(el.dataset,p),assigned);
 await student.getByRole("button",{name:"Siguiente",exact:true}).click();
 const optionB=student.getByRole("radio",{name:"B",exact:true});
 await optionB.click();
 // The controlled radio is updated only after the asynchronous answer write.
 await student.waitForFunction(()=>document.querySelectorAll('input[type="radio"][name="q2"]')[1]?.checked===true);
 assert.equal(studentAnswers.q2.choice,1);
 if(template==="classic"){
  await student.getByRole("button",{name:"Revisar marcadas"}).click();
  await student.getByRole("heading",{name:"Pregunta 1 de 2",exact:true}).waitFor();
  await student.getByRole("button",{name:"Finalizar",exact:true}).click();
 }else await student.getByRole("button",{name:"Entregar prueba",exact:true}).click();
 await student.getByRole("button",{name:"Pregunta 2, respondida",exact:true}).waitFor();
 const confirm=student.getByRole("article",{name:"Confirmación de entrega"});
 assert.deepEqual(await confirm.locator("dd").allTextContents(),["2","0","1"]);
 await student.getByRole("button",{name:"Continuar prueba"}).click();
 assert.equal(studentSubmitted,false);
 await student.getByRole("button",{name:"Entregar prueba",exact:true}).click();
 const confirmDelivery=student.getByRole("button",{name:"Confirmar entrega definitiva",exact:true});
 assert.equal(await confirmDelivery.isDisabled(),true);
 await student.getByRole("checkbox",{name:/Confirmo que deseo finalizar/}).check();
 await confirmDelivery.click();
 await student.getByRole("heading",{name:"Prueba entregada",exact:true}).waitFor();
 assert.ok(studentSubmitted);
 assert.deepEqual(await student.locator(".student-finish dd").allTextContents(),["2","0","1"]);
 assert.deepEqual(failures,[]);
 await student.close();
 console.log("Student template "+template+" browser test passed (fixed synthetic server deadline)");
 }


 // Institutional dashboards in Chromium: synthetic API fixtures, separate from HTTPS integration tests.
 const institutional=await browser.newPage({acceptDownloads:true});
 const institutionalErrors=[];
 institutional.on("pageerror",e=>institutionalErrors.push(e.message));
 const date="2026-12-01T10:00:00Z";
 const entries=[{group_id:71,academic_start_year:2026,grade_code:"eso_2",subject_id:1,validated:true,id:801,exam_version_id:91,subject_name:"Lengua CI",group_name:"2 ESO CI",scheduled_at:date},{group_id:71,academic_start_year:2026,grade_code:"eso_2",subject_id:1,validated:false,id:802,exam_version_id:91,subject_name:"Lengua CI",group_name:"2 ESO CI",scheduled_at:"2026-12-02T10:00:00Z"}];
 const visible={validated:true,suppressed:false,minimum_cell_size:5,registered:10,submitted:10,evaluation_complete:10,global_score_eligible:10,mean_percent:75,corrected:true,weighted:false,result_scale:100,reference_kind:"simulator"};
 const hidden={...visible,validated:false,suppressed:true,registered:null,submitted:null,evaluation_complete:null,global_score_eligible:null,mean_percent:null};
 const indicator={dimension:"specific_competencies",profile:"ESO",mapping_basis:"documented",label:"Comprensión CI",eligible:10,item_count:2,mean_percent:75,suppressed:false,evidence_token:"a".repeat(64)};
 const suppressedIndicator={...indicator,label:"Indicador protegido CI",eligible:null,mean_percent:null,suppressed:true,evidence_token:undefined};
 const scope={convocation_id:801,exam_version_id:91,subject:"Lengua CI",group:"2 ESO CI",scheduled_at:date};
 let stored=null,stale=false;
 await institutional.route("**/api/**",async route=>{
  const url=new URL(route.request().url()),path=url.pathname,method=route.request().method();
  const reply=(json,status=200)=>route.fulfill({json,status});
  if(path==="/api/health")return reply({database:"postgresql"});
  if(path==="/api/spaces")return reply({spaces:[{id:"analysis",name:"Análisis",description:"Docente"}]});
  if(path==="/api/teacher/me")return reply({id:9,idea_id:"ci_leadership",roles:["leadership"]});
  if(path.startsWith("/api/teacher/spaces/"))return reply({available:true});
  if(path==="/api/teacher/analysis/convocations"||path==="/api/teacher/reports/convocations")return reply({convocations:entries});
  if(path==="/api/teacher/analysis/convocations/801")return reply(visible);
  if(path==="/api/teacher/analysis/convocations/802")return reply(hidden);
  if(path==="/api/teacher/analysis/convocations/801/competencies")return reply({indicators:[indicator,suppressedIndicator],grouped_items_excluded_from_curriculum:0});
  if(path==="/api/teacher/analysis/comparison")return reply({exam_version_id:91,truncated:false,convocations:entries.map((e,i)=>({convocation_id:e.id,scheduled_at:e.scheduled_at,group_name:e.group_name,subject_name:e.subject_name,group_id:e.group_id,academic_start_year:e.academic_start_year,grade_code:e.grade_code,subject_id:e.subject_id,statistics:i?hidden:visible}))});
  if(path==="/api/teacher/reports/preview"){const q=route.request().postDataJSON();return reply({...q,status:"draft",generated_at:date,scope,statistics:visible,competencies:{indicators:[indicator]},methodology:"Metodología sintética",limitations:["No oficial"]});}
  if(path==="/api/teacher/reports/drafts"&&method==="POST"){
   const body=route.request().postDataJSON();
   assert.equal(body.actions[0].evidence_token,indicator.evidence_token);
   stored={id:81,revision:1,content:{request:body.request,report:{...body.request,status:"draft",generated_at:date,scope,statistics:visible,competencies:{indicators:[indicator]},methodology:"Metodología sintética",limitations:["No oficial"]},actions:body.actions}};
   return reply(stored,201);
  }
  if(path==="/api/teacher/reports/drafts")return reply({drafts:stored?[{id:81,revision:stored.revision,recipient:stored.content.request.recipient,scope}]:[]});
  if(path==="/api/teacher/reports/drafts/81"&&method==="DELETE"){stored=null;return reply({ok:true});}
  if(path==="/api/teacher/reports/drafts/81")return reply(stored);
  if(/^\/api\/teacher\/reports\/drafts\/81\/(pdf|docx)$/.test(path)){
   assert.equal(url.searchParams.get("expected_revision"),"1");
   if(stale)return reply({detail:"Revisión desactualizada."},409);
   const pdf=path.endsWith("/pdf");
   return route.fulfill({status:200,contentType:pdf?"application/pdf":"application/vnd.openxmlformats-officedocument.wordprocessingml.document",body:pdf?"%PDF-synthetic":"synthetic-docx"});
  }
  return reply({});
 });
 await institutional.goto(process.env.BROWSER_BASE_URL||"http://127.0.0.1:8080");
 await institutional.getByRole("button",{name:"Acceso docente"}).click();
 const openSpace=async name=>institutional.locator("article").filter({has:institutional.getByRole("heading",{name,exact:true})}).getByRole("button",{name:"Abrir "+name,exact:true}).click();
 await openSpace("Análisis");
 await institutional.getByRole("combobox",{name:"Convocatoria",exact:true}).selectOption("801");
 await institutional.getByText("75 %",{exact:true}).waitFor();
 await institutional.getByText("Evaluación validada",{exact:true}).waitFor();
 const validatedFilter=institutional.getByRole("checkbox",{name:"Mostrar solo evaluaciones validadas"});
 await validatedFilter.check();
 assert.equal(await institutional.getByRole("combobox",{name:"Convocatoria",exact:true}).locator("option[value=\"802\"]").count(),0);
 await validatedFilter.uncheck();
 await institutional.getByRole("combobox",{name:"Convocatoria",exact:true}).selectOption("801");
 await institutional.getByRole("button",{name:"Consultar análisis competencial"}).click();
 await institutional.getByRole("rowheader",{name:"Competencias específicas: Comprensión CI",exact:true}).waitFor();
 await institutional.getByText("Datos suprimidos por privacidad",{exact:true}).waitFor();
 await institutional.getByRole("button",{name:"Comparar convocatorias de la misma versión"}).click();
 await institutional.getByRole("combobox",{name:"Grupo para evolución"}).selectOption("2026:71");
 await institutional.getByText(/Variación entre primera y última convocatoria visible: No calculable/).waitFor();
 await institutional.getByRole("combobox",{name:"Convocatoria",exact:true}).selectOption("802");
 await institutional.getByText(/Datos suprimidos por privacidad: mínimo/).waitFor();
 await institutional.getByText("Resultados provisionales: sujetos a cambios",{exact:true}).waitFor();
 await institutional.getByRole("button",{name:"Volver al escritorio"}).click();
 await openSpace("Informes");
 await institutional.getByRole("combobox",{name:"Convocatoria",exact:true}).selectOption("801");
 await institutional.getByLabel("Finalidad",{exact:true}).fill("Finalidad sintética CI");
 await institutional.getByRole("button",{name:"Generar borrador"}).click();
 await institutional.getByRole("heading",{name:"Informe de resultados del simulador"}).waitFor();
 await institutional.getByText("Evaluación validada",{exact:true}).waitFor();
 await institutional.getByRole("button",{name:"Añadir actuación de mejora"}).click();
 await institutional.getByLabel("Evidencia asociada").selectOption("0");
 await institutional.getByLabel("Actuación propuesta").fill("Refuerzo CI");
 institutional.once("dialog",d=>d.accept());
 await institutional.getByRole("button",{name:"Guardar borrador",exact:true}).click();
 await institutional.getByText("Borrador guardado. Revise las evidencias recalculadas.",{exact:true}).waitFor();
 for(const [label,ext] of [["Descargar PDF guardado","pdf"],["Descargar Word editable","docx"]]){
  const download= institutional.waitForEvent("download");
  await institutional.getByRole("button",{name:label}).click();
  assert.equal((await download).suggestedFilename(),"informe-81-r1-borrador."+ext);
  await institutional.getByText(ext.toUpperCase()+" de la revisión guardada preparado.",{exact:true}).waitFor();
 }
 stale=true;
 await institutional.getByRole("button",{name:"Descargar Word editable"}).click();
 await institutional.getByText("Revisión desactualizada.",{exact:true}).waitFor();
 institutional.once("dialog",d=>d.accept());
 await institutional.getByRole("button",{name:"Eliminar borrador",exact:true}).click();
 await institutional.getByRole("button",{name:"Recuperar",exact:true}).waitFor({state:"detached"});
 assert.equal(stored,null);
 assert.deepEqual(institutionalErrors,[]);
 await institutional.close();
 console.log("Institutional analysis and report browser workflow passed (mock API)");

 // Staff administration and workspace grouping; API fixtures only.
 const staffAdmin=await browser.newPage();
 let accounts=[],createdStaff=null,updatedStaff=null,academicYears=[],createdYear=null,createdGroup=null,trainingGroups=[];
 await staffAdmin.route("**/api/**",async route=>{
  const path=new URL(route.request().url()).pathname,method=route.request().method();
  const reply=(json,status=200)=>route.fulfill({json,status});
  if(path==="/api/health")return reply({database:"postgresql"});
  if(path==="/api/spaces")return reply({spaces:[{id:"admin",name:"Administración",description:"CI"}]});
  if(path==="/api/admin/status")return reply({configured:true});
  if(path==="/api/admin/institution")return reply({institution:{name:"Centro CI",code:"",locality:"",province:"",contact_email:"",ordinary_capacity:30,administrative_capacity:33},years:academicYears,subjects:[],groups:trainingGroups});
  if(path==="/api/admin/institution/years"&&method==="POST"){createdYear=route.request().postDataJSON();academicYears=[{id:71,start_year:createdYear.start_year,active:false}];return reply({id:71},201);}
  if(path==="/api/admin/institution/years/71/activate"&&method==="PUT"){academicYears[0].active=true;return reply({ok:true});}
  if(path==="/api/admin/institution/groups"&&method==="POST"){createdGroup=route.request().postDataJSON();trainingGroups=[{id:72,...createdGroup,exceptional_authorized:false}];return reply({id:72},201);}
  if(path==="/api/admin/teachers"&&method==="POST"){
   createdStaff=route.request().postDataJSON();accounts=[{id:501,...createdStaff,enabled:true,activated:false}];
   return reply({id:501,activation_code:"synthetic-activation-code",expires_at:"2027-01-01T10:00:00Z"},201);
  }
  if(path==="/api/admin/teachers/501/permissions"&&method==="PUT"){
   updatedStaff=route.request().postDataJSON();accounts=[{...accounts[0],...updatedStaff}];return reply({ok:true});
  }
  if(path==="/api/admin/teachers")return reply({teachers:accounts});
  return reply({});
 });
 await staffAdmin.goto(process.env.BROWSER_BASE_URL||"http://127.0.0.1:8080");
 await staffAdmin.getByRole("button",{name:"Abrir administración"}).click();
 const adminNav=staffAdmin.getByRole("navigation",{name:"Menú de administración"});
 await adminNav.getByRole("button",{name:"Ollama · Beta",exact:true}).click();
 await staffAdmin.getByRole("heading",{name:/Ollama.*Beta · En pruebas/}).waitFor();
 await staffAdmin.getByText(/Ollama está deshabilitado/).waitFor();
 console.log("Ollama beta label and inactive server passed (mock API)");
 await adminNav.getByRole("button",{name:"Cursos académicos",exact:true}).click();
 await staffAdmin.getByLabel("Curso académico",{exact:true}).selectOption("2026");
 await staffAdmin.getByRole("button",{name:"Añadir curso 2026-2027"}).click();
 await staffAdmin.getByText("Curso activo: 2026-2027",{exact:true}).waitFor();
 assert.deepEqual(createdYear,{start_year:2026});
 await adminNav.getByRole("button",{name:"Grupos",exact:true}).click();
 assert.equal(await staffAdmin.getByLabel("Curso académico del grupo",{exact:true}).inputValue(),"71");
 await staffAdmin.getByLabel("Grupo",{exact:true}).fill("2 ESO A");
 await staffAdmin.getByLabel("Nivel educativo",{exact:true}).selectOption("eso_2");
 await staffAdmin.getByRole("button",{name:"Crear grupo",exact:true}).click();
 await staffAdmin.getByRole("button",{name:"Editar capacidad",exact:true}).waitFor();
 assert.equal(createdGroup.year_id,71);
 assert.equal(createdGroup.grade_code,"eso_2");
 await adminNav.getByRole("button",{name:"Inicio",exact:true}).click();
 await staffAdmin.getByRole("button",{name:"Grupos del curso activo 1"}).waitFor();
 await staffAdmin.getByRole("button",{name:"Plegar menú"}).click();
 await staffAdmin.getByRole("button",{name:"Expandir menú"}).click();
 for(const width of [390,768,1366]){await staffAdmin.setViewportSize({width,height:844});assert.ok(await staffAdmin.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));}
 await adminNav.getByRole("button",{name:"Profesorado",exact:true}).click();
 const createStaff=staffAdmin.locator("form").filter({has:staffAdmin.getByRole("heading",{name:"Alta docente",exact:true})});
 await createStaff.getByLabel("Identificador IdEA").fill("ci_staff");
 await createStaff.getByLabel("Correo corporativo").fill("staff@example.invalid");
 await createStaff.getByLabel("Configuración predefinida").selectOption({label:"Profesorado aplicador"});
 assert.equal(await createStaff.getByRole("checkbox",{name:"Aplicador",exact:true}).isChecked(),true);
 assert.equal(await createStaff.getByRole("checkbox",{name:"Gestor",exact:true}).isChecked(),false);
 await createStaff.getByRole("checkbox",{name:"Corrector",exact:true}).check();
 assert.equal(createdStaff,null);
 await createStaff.getByRole("button",{name:"Crear cuenta y código"}).click();
 await staffAdmin.getByRole("heading",{name:"Código de activación privado"}).waitFor();
 assert.deepEqual(createdStaff.roles,["applicator","corrector"]);
 const editStaff=staffAdmin.locator("form").filter({has:staffAdmin.getByRole("heading",{name:"ci_staff",exact:true})});
 await editStaff.getByLabel("Configuración predefinida").selectOption({label:"Equipo directivo (gestión, análisis e informes)"});
 assert.equal(updatedStaff,null);
 assert.equal(await editStaff.getByRole("checkbox",{name:"Aplicador",exact:true}).isChecked(),false);
 const permissionDialog=staffAdmin.waitForEvent("dialog").then(async dialog=>{assert.equal(dialog.type(),"confirm");assert.match(dialog.message(),/revocarán las sesiones/);await dialog.accept()});
 const permissionResponse=staffAdmin.waitForResponse(response=>response.request().method()==="PUT"&&new URL(response.url()).pathname.endsWith("/permissions"));
 await Promise.all([permissionDialog,permissionResponse,editStaff.getByRole("button",{name:"Guardar permisos"}).click()]);
 await editStaff.getByText("Permisos guardados",{exact:true}).waitFor();
 assert.deepEqual(updatedStaff,{roles:["manager","leadership"],enabled:true});
 await staffAdmin.close();
 for(const roleSet of [["applicator"],["manager"],["manager","applicator"]]){
  const staffPage=await browser.newPage();
  let assignedRead=false;
  await staffPage.route("**/api/**",async route=>{
   const url=new URL(route.request().url()),path=url.pathname;
   let data={};
   if(path==="/api/health")data={database:"postgresql"};
   else if(path==="/api/spaces")data={spaces:[{id:"applicator",name:"Profesorado",description:"CI"}]};
   if(path==="/api/teacher/me")data={id:501,idea_id:"ci_staff",roles:roleSet};
   if(path.startsWith("/api/teacher/spaces/"))data={available:true};
   if(path==="/api/teacher/convocations"){
    assignedRead=url.searchParams.get("assigned_only")==="true";
    data={convocations:[{id:601,title:"Prueba pendiente CI",group_name:"2 ESO",subject_name:"Lengua",status:"draft"},{id:602,title:"Prueba finalizada CI",group_name:"2 ESO",subject_name:"Lengua",status:"closed"}]};
   }
   await route.fulfill({json:data});
  });
  await staffPage.goto(process.env.BROWSER_BASE_URL||"http://127.0.0.1:8080");
  await staffPage.getByRole("button",{name:"Acceso docente"}).click();
  await staffPage.getByText("Usuario: ci_staff",{exact:true}).waitFor();
  assert.equal(await staffPage.getByRole("heading",{name:"Profesorado de gestión",exact:true}).count(),roleSet.includes("manager")?1:0);
  assert.equal(await staffPage.getByRole("heading",{name:"Profesorado aplicador y corrector",exact:true}).count(),roleSet.includes("applicator")?1:0);
  assert.equal(await staffPage.getByRole("heading",{name:"Corrector",exact:true}).count(),0);
  if(roleSet.includes("applicator")){
   await staffPage.locator("article").filter({has:staffPage.getByRole("heading",{name:"Aplicador",exact:true})}).getByRole("button",{name:"Abrir Aplicador",exact:true}).click();
   await staffPage.getByRole("heading",{name:"Prueba pendiente CI"}).waitFor();
   assert.equal(assignedRead,true);
   assert.equal(await staffPage.getByRole("heading",{name:"Prueba finalizada CI"}).count(),0);
   await staffPage.getByLabel("Estado de mis pruebas").selectOption("closed");
   await staffPage.getByRole("heading",{name:"Prueba finalizada CI"}).waitFor();
   assert.equal(await staffPage.getByRole("button",{name:"Abrir prueba",exact:true}).count(),0);
  }
  await staffPage.close();
 }
 console.log("Staff administration presets, granular permissions and workspace grouping passed (mock API)");
} catch(error) {
 for(const context of browser.contexts())for(const p of context.pages()){
  console.error("Synthetic browser state:",(await p.locator("body").innerText().catch(()=>"Unavailable")).slice(0,12000));
 }
 throw error;
} finally {await browser.close();}
