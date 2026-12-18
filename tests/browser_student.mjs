import { chromium } from "playwright";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
// Only the disposable CI portal, with its separate TLS health and hostname
// checks already exercised by other CI steps. Never use real credentials.
const fixture=JSON.parse(readFileSync(0,"utf8"));
const browser=await chromium.launch({headless:true});
try {
 const context=await browser.newContext({ignoreHTTPSErrors:true,viewport:{width:1366,height:768}});
 const page=await context.newPage();
 page.setDefaultTimeout(15000);
 let pageErrors=0;
 page.on("pageerror",()=>pageErrors++);
 const base="https://localhost:8444";
 const answerWrites=[];
 const submissions=[];
 page.on("response",response=>{
  const path=new URL(response.url()).pathname;
  if(path.startsWith("/api/student/answers/")&&response.request().method()==="PUT")answerWrites.push(response.status());
  if(path==="/api/student/submit"&&response.request().method()==="POST")submissions.push(response.status());
 });
 await page.goto(base);
 const access=page.getByRole("form",{name:"Acceso al simulacro"});
 await access.getByLabel("Convocatoria",{exact:true}).fill(fixture.convocation);
 await access.getByLabel("Usuario ficticio").fill(fixture.username);
 const alert=access.getByRole("alert");
 const loginButton=access.getByRole("button",{name:"Acceder a la prueba"});
 const password=access.getByLabel("Contraseña de la tarjeta");
 await password.fill("corta");
 await loginButton.click();
 await alert.getByText(/longitud de la contraseña/).waitFor();
 await password.fill("clave-de-prueba-ficticia");
 await loginButton.click();
 await alert.getByText(/contraseña de la tarjeta es incorrecta/).waitFor();
 assert.equal(await access.getByLabel("Convocatoria",{exact:true}).inputValue(),fixture.convocation);
 assert.equal(await access.getByLabel("Usuario ficticio").inputValue(),fixture.username);
 assert.equal(await password.inputValue(),"");
 assert.equal(await alert.evaluate(e=>document.activeElement===e),true);
 await access.getByLabel("Contraseña de la tarjeta").fill(fixture.password);
 await access.getByRole("button",{name:"Acceder a la prueba"}).click();
 const instructions=page.getByRole("heading",{name:"Instrucciones de tu convocatoria"});
 await instructions.waitFor();
 assert.equal(await page.locator(".student-space").getAttribute("data-template"),fixture.template);
 assert.equal(await page.getByRole("button",{name:"Acceso docente"}).count(),0);
 await page.getByText("Centro ficticio CI",{exact:true}).waitFor();
 const before=await page.evaluate(async()=>await (await fetch("/api/student/me")).json());
 await page.getByRole("button",{name:"Ir a las preguntas"}).click();
 await page.getByRole("heading",{name:"Pregunta 1 de 2",exact:true}).waitFor();
 const question=page.locator(".student-question");
 // React controls the selection from the server-confirmed answer. A synchronous
 // check() can observe the old state while the PUT is still pending.
 const pendingAnswer=page.waitForResponse(r=>new URL(r.url()).pathname.startsWith("/api/student/answers/")&&r.request().method()==="PUT");
 await question.getByRole("radio").first().click();
 assert.equal((await pendingAnswer).status(),200,"Answer write failed");
 await page.getByText("Respuesta guardada",{exact:true}).waitFor();
 await page.waitForFunction(()=>document.querySelector(".student-question input[type=radio]")?.checked===true);
 await page.getByRole("button",{name:"Marcar para revisión",exact:true}).click();
 await page.getByRole("button",{name:"Quitar marca",exact:true}).waitFor();
 await page.getByRole("button",{name:"Siguiente",exact:true}).click();
 await page.getByRole("heading",{name:"Pregunta 2 de 2",exact:true}).waitFor();
 // React controls the selection from the server-confirmed answer. A synchronous
 // check() can observe the old state while the PUT is still pending.
 const pendingAnswer2=page.waitForResponse(r=>new URL(r.url()).pathname.startsWith("/api/student/answers/")&&r.request().method()==="PUT");
 await question.getByRole("radio").first().click();
 assert.equal((await pendingAnswer2).status(),200,"Answer write failed");
 await page.getByText("Respuesta guardada",{exact:true}).waitFor();
 await page.waitForFunction(()=>document.querySelector(".student-question input[type=radio]")?.checked===true);
 await page.reload();
 await instructions.waitFor();
 const after=await page.evaluate(async()=>await (await fetch("/api/student/me")).json());
 assert.equal(after.expires_at,before.expires_at,"Reload must not reset deadline");
 await page.getByRole("button",{name:"Ir a las preguntas"}).click();
 await page.getByRole("button",{name:"Quitar marca",exact:true}).waitFor();
 assert.equal(await question.getByRole("radio").first().isChecked(),true);
 await page.getByRole("button",{name:"Siguiente",exact:true}).click();
 assert.equal(await question.getByRole("radio").first().isChecked(),true);
 await page.getByRole("button",{name:"Entregar prueba",exact:true}).click();
 const confirmation=page.locator('[aria-label="Confirmación de entrega"]');
 const submit=confirmation.getByRole("button",{name:"Confirmar entrega definitiva"});
 await submit.waitFor();
 assert.equal(await submit.isDisabled(),true);
 await confirmation.getByRole("checkbox").check();
 await submit.click();
 await page.getByRole("heading",{name:"Prueba entregada",exact:true}).waitFor();
 assert.equal(await question.count(),0);
 await page.reload();
 await page.getByRole("heading",{name:"Prueba entregada",exact:true}).waitFor();
 const stored=await page.evaluate(async()=>await (await fetch("/api/student/exam")).json());
 assert.equal(stored.submitted,true);
 assert.equal(Object.values(stored.answers).filter(a=>a.choice===0).length,2);
 assert.equal(Object.values(stored.answers).filter(a=>a.review).length,1);
 assert.equal(answerWrites.length,3);
 assert.ok(answerWrites.every(status=>status===200));
 assert.deepEqual(submissions,[200]);
 assert.equal(pageErrors,0);
 await context.close();
 console.log("Student browser flow passed:",fixture.template);
}finally{await browser.close()}
