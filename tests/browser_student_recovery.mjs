import { chromium } from "playwright";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
// Disposable CI only. No real credentials or external resources.
const fixture=JSON.parse(readFileSync(0,"utf8"));
const browser=await chromium.launch({headless:true});
try {
 const context=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1366,height:768}});
 const page=await context.newPage();
 page.setDefaultTimeout(15000);
 let pageErrors=0;
 page.on("pageerror",()=>pageErrors++);
 await page.goto("https://localhost:8444");
 const access=page.getByRole("form",{name:"Acceso al simulacro"});
 await access.getByLabel("Convocatoria",{exact:true}).fill(fixture.convocation);
 await access.getByLabel("Usuario ficticio").fill(fixture.username);
 await access.getByLabel("Contraseña de la tarjeta").fill(fixture.password);
 await access.getByRole("button",{name:"Acceder a la prueba"}).click();
 const instructions=page.getByRole("heading",{name:"Instrucciones de tu convocatoria"});
 await instructions.waitFor();
 const snapshot=()=>page.evaluate(async()=>await (await fetch("/api/student/exam",{cache:"no-store"})).json());
 const deadline=()=>page.evaluate(async()=> (await (await fetch("/api/student/me",{cache:"no-store"})).json()).expires_at);
 const before=await deadline();
 await page.getByRole("button",{name:"Ir a las preguntas"}).click();
 const input=page.getByLabel("Respuesta escrita");
 await input.waitFor();
 const initial=await snapshot();
 const qid=initial.questions[0].id;
 const first="Respuesta inicial sintética";
 const revised="Respuesta recuperada tras interrupción CI";
 await input.fill(first);
 await page.getByText("Respuesta guardada",{exact:true}).waitFor();
 assert.equal((await snapshot()).answers[qid].text,first);
 // Deterministic transport failure of the actual answer request, not mock success.
 const answerRoute="**/api/student/answers/*";
 let failed=0;
 const drop=async route=>{if(route.request().method()==="PUT"){failed++;await route.abort("internetdisconnected")}else await route.continue()};
 await page.route(answerRoute,drop);
 await context.setOffline(true);
 await input.fill("Borrador temporal sin conexión");
 await page.getByText(/Sin conexión. Hay cambios sin guardar/).waitFor();
 assert.equal(await page.getByText("Respuesta guardada",{exact:true}).count(),0);
 assert.equal(await page.getByRole("button",{name:"Entregar prueba",exact:true}).isDisabled(),true);
 await input.fill(revised);
 await context.setOffline(false);
 await page.getByText(/No se pudo guardar automáticamente/).waitFor();
 assert.equal(failed,1);
 assert.equal(await input.inputValue(),revised);
 assert.equal((await snapshot()).answers[qid].text,first);
 assert.equal(await page.getByRole("button",{name:"Entregar prueba",exact:true}).isDisabled(),true);
 // Restore network and exercise the browser's online event retry.
 await page.unroute(answerRoute,drop);
 await context.setOffline(true);
 await context.setOffline(false);
 await page.getByText("Respuesta guardada",{exact:true}).waitFor();
 assert.equal((await snapshot()).answers[qid].text,revised);
 await page.reload();
 await instructions.waitFor();
 assert.equal(await deadline(),before);
 await page.getByRole("button",{name:"Ir a las preguntas"}).click();
 await input.waitFor();
 await page.waitForFunction(value=>document.querySelector(".student-question textarea")?.value===value,revised);
 await page.getByRole("button",{name:"Entregar prueba",exact:true}).click();
 const confirmation=page.locator('[aria-label="Confirmación de entrega"]');
 await confirmation.getByRole("checkbox").check();
 // Send the real POST once, then discard its successful response. The
 // browser must reconcile the committed submission through GET /exam.
 let submitRequests=0,committedResponses=0,reconciliationReads=0;
 const submitRoute="**/api/student/submit";
 const examRoute="**/api/student/exam";
 await page.route(examRoute,async route=>{
  if(route.request().method()==="GET"&&committedResponses>0)reconciliationReads++;
  await route.continue();
 });
 await page.route(submitRoute,async route=>{
  if(route.request().method()!=="POST"){await route.continue();return}
  submitRequests++;
  const response=await route.fetch({maxRetries:0});
  assert.equal(response.status(),200);
  assert.equal((await response.json()).submitted,true);
  committedResponses++;
  await route.abort("connectionreset");
 });
 const submit=confirmation.getByRole("button",{name:"Confirmar entrega definitiva"});
 await submit.evaluate(button=>{button.click();button.click()});
 await page.getByRole("heading",{name:"Prueba entregada",exact:true}).waitFor();
 assert.equal(submitRequests,1,"Duplicate browser submission");
 assert.equal(committedResponses,1,"Missing real server commitment");
 assert.ok(reconciliationReads>=1,"Browser did not reconcile submission");
 assert.equal(await page.getByRole("button",{name:"Entregar prueba",exact:true}).count(),0);
 await page.unroute(submitRoute);
 await page.unroute(examRoute);
 await page.reload();
 await page.getByRole("heading",{name:"Prueba entregada",exact:true}).waitFor();
 // A replay of the authenticated POST must be idempotent on the server.
 const replay=await page.evaluate(async()=>{
  const response=await fetch("/api/student/submit",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"});
  return {status:response.status,body:await response.json()};
 });
 assert.equal(replay.status,200);
 assert.equal(replay.body.submitted,true);
 console.log("Student browser lost submission response and duplicate protection passed");
 const stored=await snapshot();
 assert.equal(stored.submitted,true);
 assert.equal(stored.answers[qid].text,revised);
 assert.equal(pageErrors,0);
 await context.close();
 console.log("Student browser autosave and interrupted write recovery passed");
}finally{await browser.close()}
