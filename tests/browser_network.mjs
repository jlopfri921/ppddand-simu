import {chromium} from 'playwright';
import {readFile} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const b=await chromium.launch({headless:true});
try {
 const t=await b.newPage();
 t.setDefaultTimeout(4500);
 const errors=[];
 t.on('pageerror',e=>errors.push(e.message));
 for(const [i,mode] of ['local','ip','interno','privado','vps','tunel'].entries()){
  await t.goto(pathToFileURL('frontend/public/red.html').href);
  await t.setViewportSize({width:i%2?390:1366,height:850});
  await t.locator('.card').nth(i).click();
  await t.locator('#advanced').check();
  await t.locator('#next').click();
  if(mode==='privado')await t.locator('[name=provider]').selectOption('manual');
  const inputs={domain:mode==='interno'?'campina.internal':'centro.es',rg:'192.168.10.0/24',ra:'192.168.20.0/24',ip:'192.168.10.6',email:'tic@centro.es',uuid:'00000000-0000-0000-0000-000000000001'};
  for(const [key,value] of Object.entries(inputs)){
   const field=t.locator('[name='+key+']');
   if(await field.count())await field.fill(value);
  }
  assert(await t.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  await t.locator('form .primary').click();
  const dl=t.waitForEvent('download');await t.locator('#save').click();
  const p=JSON.parse(await readFile(await (await dl).path(),'utf8'));
  assert.equal(p.mode,mode);
  if(mode==='privado')assert.equal(p.email,inputs.email);
  await t.locator('#third .back').click();
  assert.equal(await t.locator('#second').isVisible(),true)
 }
 assert.deepEqual(errors,[]);
 console.log('Six network profiles, mobile layout and download passed');
}finally{await b.close()}
