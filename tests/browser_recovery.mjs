import {chromium} from "playwright";
import assert from "node:assert/strict";
const browser=await chromium.launch({headless:true});
const base=process.env.BROWSER_BASE_URL||"http://127.0.0.1:8080";
try{
 const page=await browser.newPage();
 await page.addInitScript(()=>{
  Object.defineProperty(Storage.prototype,"getItem",{value(){throw new DOMException("Storage unavailable","SecurityError")}});
  Object.defineProperty(Storage.prototype,"setItem",{value(){throw new DOMException("Storage unavailable","SecurityError")}});
 });
 await page.goto(base);
 await page.getByRole("heading",{name:"Simulador Pruebas de Diagnóstico Andalucía"}).waitFor();
 await page.getByRole("button",{name:"Modo oscuro"}).click();
 assert.equal(await page.locator("html").getAttribute("data-theme"),"dark");
 await page.close();

 const failing=await browser.newPage();
 const marker="synthetic-private-render-value";
 await failing.route("**/api/public/identity",route=>route.fulfill({json:{center_name:{private:marker},official_assessment:false,version:"test"}}));
 await failing.goto(base);
 await failing.getByRole("heading",{name:"Simulador Pruebas de Diagnóstico Andalucía"}).waitFor();
 await failing.getByRole("status").filter({hasText:"PostgreSQL conectado"}).waitFor();
 assert.ok(!(await failing.locator("body").innerText()).includes(marker));
 assert.equal(await failing.getByRole("alert").count(),0);
 await failing.close();

 const broken=await browser.newPage();
 await broken.route("**/api/spaces",route=>route.fulfill({json:{spaces:[{id:"manager",name:{private:marker},description:"test"}]}}));
 await broken.goto(base);
 await broken.getByRole("status").filter({hasText:"Servicio no disponible"}).waitFor();
 assert.ok(!(await broken.locator("body").innerText()).includes(marker));
 assert.equal(await broken.getByRole("alert").count(),0);
 await broken.close();
 console.log("Browser recovery: blocked storage and malformed public responses verified");
 // Public identity and entry navigation use the actual frontend and synthetic API identity.
 const identity=await browser.newPage();
 const errors=[];
 identity.on("pageerror",e=>errors.push(e.message));
 await identity.route("**/api/public/identity",route=>route.fulfill({json:{center_name:"IES Candidata Sintetica",official_assessment:false,version:"0.1.0-test"}}));
 await identity.goto(base);
 await identity.getByText("IES Candidata Sintetica",{exact:true}).waitFor();
 await identity.getByText("SIMULADOR EDUCATIVO · NO OFICIAL",{exact:true}).waitFor();
 await identity.getByText("No es una prueba oficial de la Junta de Andalucía.",{exact:true}).waitFor();
 await identity.getByRole("button",{name:"Abrir administración"}).click();
 await identity.getByRole("button",{name:"Volver al inicio"}).click();
 await identity.getByRole("button",{name:"Acceso docente"}).first().click();
 await identity.getByRole("heading",{name:"Acceso del profesorado",exact:true}).waitFor();
 await identity.getByRole("button",{name:"Volver al inicio"}).click();
 await identity.getByRole("button",{name:"Acceso al simulacro"}).click();
 await identity.getByText("IES Candidata Sintetica",{exact:true}).first().waitFor();
 await identity.getByRole("button",{name:"Volver al inicio"}).click();
 await identity.getByRole("button",{name:"Modo oscuro"}).click();
 assert.equal(await identity.locator("html").getAttribute("data-theme"),"dark");
 await identity.reload();
 await identity.getByRole("button",{name:"Modo claro"}).waitFor();
 assert.equal(await identity.locator("html").getAttribute("data-theme"),"dark");
 await identity.getByRole("button",{name:"Modo claro"}).click();
 assert.equal(await identity.locator("html").getAttribute("data-theme"),"light");
 assert.deepEqual(errors,[]);
 await identity.close();
 console.log("Browser navigation, institution identity and persisted theme passed");

}finally{await browser.close()}
