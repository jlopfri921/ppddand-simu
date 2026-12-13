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
 assert.equal(await identity.getByRole("button",{name:"Acceso al simulacro"}).count(),0);
 const pupil=await browser.newPage({ignoreHTTPSErrors:true});
 pupil.on("pageerror",e=>errors.push(e.message));
 await pupil.route("**/api/public/identity",route=>route.fulfill({json:{center_name:"IES Candidata Sintetica",official_assessment:false,version:"0.1.0-test"}}));
 await pupil.goto(process.env.STUDENT_BROWSER_BASE_URL||"https://localhost:8444");
 await pupil.locator(".student-identity").getByText("IES Candidata Sintetica",{exact:true}).waitFor();
 assert.equal(await pupil.getByRole("button",{name:"Acceso docente"}).count(),0);
 assert.equal(await pupil.getByRole("button",{name:"Abrir administración"}).count(),0);
 await pupil.close();
 await identity.getByRole("button",{name:"Modo oscuro"}).click();
 assert.equal(await identity.locator("html").getAttribute("data-theme"),"dark");
 await identity.reload();
 await identity.getByRole("button",{name:"Modo claro"}).waitFor();
 assert.equal(await identity.locator("html").getAttribute("data-theme"),"dark");
 await identity.getByRole("button",{name:"Modo claro"}).click();
 assert.equal(await identity.locator("html").getAttribute("data-theme"),"light");
 assert.deepEqual(errors,[]);

 // Actual computed colors, not duplicated CSS constants.
 const contrast=await identity.evaluate(()=>{
  function luminance(color){
   const parts=color.match(/[\d.]+/g).slice(0,3).map(Number);
   return parts.map(v=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4}).reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
  }
  function ratio(a,b){const x=luminance(a),y=luminance(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05)}
  const results=[];
  for(const theme of ["light","dark"]){
   document.documentElement.dataset.theme=theme;
   const root=getComputedStyle(document.documentElement);
   for(const selector of ["main h1","header .tag","header button","main article","footer"]){
    const el=document.querySelector(selector);if(!el)throw Error("Missing "+selector);
    const css=getComputedStyle(el);
    let node=el,bg=css.backgroundColor;
    while(node.parentElement&&(bg==="rgba(0, 0, 0, 0)"||bg==="transparent")){node=node.parentElement;bg=getComputedStyle(node).backgroundColor}
    results.push({theme,selector,ratio:ratio(css.color,bg)});
   }
  }
  document.documentElement.dataset.theme="light";
  return results;
 });
 for(const sample of contrast)assert.ok(sample.ratio>=4.5,JSON.stringify(sample));
 await identity.reload();
 await identity.getByRole("button",{name:"Abrir administración"}).waitFor();
 await identity.keyboard.press("Tab");
 assert.equal(await identity.getByRole("link",{name:"Saltar al contenido principal"}).evaluate(el=>el===document.activeElement),true);
 await identity.keyboard.press("Enter");
 assert.equal(await identity.locator("#main-content").evaluate(el=>el===document.activeElement),true);
 for(const width of [320,390,768,1366,1920]){
  await identity.setViewportSize({width,height:844});
  assert.ok(await identity.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2),"Home overflow at "+width);
 }
 console.log("Browser computed contrast, keyboard skip and responsive home passed");
 await identity.close();
 console.log("Browser navigation, institution identity and persisted theme passed");

}finally{await browser.close()}
