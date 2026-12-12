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
}finally{await browser.close()}
