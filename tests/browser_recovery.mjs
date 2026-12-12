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
 await failing.getByRole("heading",{name:"No se puede mostrar esta pantalla"}).waitFor();
 assert.equal(await failing.getByRole("alert").count(),1);
 assert.ok(!(await failing.locator("body").innerText()).includes(marker));
 assert.ok((await failing.getByRole("alert").innerText()).includes("docente aplicador"));
 const dialogPromise=failing.waitForEvent("dialog");
 const click=failing.getByRole("button",{name:"Recargar aplicación"}).click();
 const dialog=await dialogPromise;
 assert.equal(dialog.type(),"confirm");
 await dialog.dismiss();
 await click;
 await failing.getByRole("heading",{name:"No se puede mostrar esta pantalla"}).waitFor();
 console.log("Browser recovery: blocked storage, fallback, privacy and cancelled reload verified");
}finally{await browser.close()}
