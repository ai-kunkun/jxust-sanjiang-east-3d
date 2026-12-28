// Smoke-test the network, 4K file:// and phone gallery without a live GPU server.
import {launch,url,out} from './browser-util.mjs'
import assert from 'node:assert/strict'
import {mkdir,writeFile} from 'node:fs/promises'
import {pathToFileURL} from 'node:url'
import {resolve} from 'node:path'
const browser=await launch(),stats=[]
const offline=!!process.env.GALLERY
const local=offline?pathToFileURL(resolve(process.env.GALLERY,'index.html')).href:url+'gallery/'
const partial=process.argv.includes('--partial')
await mkdir(out,{recursive:true})
try{
 for(const [width,height] of [[1440,884],[390,844],[360,760],[820,414]]){
  const mobile=width<960
  const context=await browser.newContext({viewport:{width,height},hasTouch:mobile,isMobile:mobile,deviceScaleFactor:1,offline})
  const page=await context.newPage()
  const errors=[]
  page.on('pageerror',e=>errors.push(String(e)))
  page.on('response',r=>{if(r.status()>=400&&!r.url().endsWith('favicon.ico'))errors.push([r.status(),r.url()])})
  page.on('request',r=>{if(offline&&r.url().startsWith('http'))errors.push('External URL in local gallery')})
  const image=async()=>await page.waitForFunction(()=>document.querySelector('#status').hidden&&document.querySelector('#primary').naturalWidth>0,undefined,{timeout:30000})
  const photo=async name=>await page.screenshot({type:'jpeg',quality:91,path:out+'/'+width+'-'+name+'.jpg'})
  await page.goto(local,{waitUntil:'domcontentloaded',timeout:75000})
  await image()
  await page.evaluate(()=>document.fonts.ready)
  await photo('open')
  const initial=await page.evaluate(()=>({url:location.hash,title:document.title,w:primary.naturalWidth,
     count:document.querySelectorAll('#rail button').length,scroll:document.body.scrollWidth,
     requests:performance.getEntriesByType('resource').filter(o=>o.name.includes('thumb/')).length}))
  assert.equal(initial.count,70)
  assert.equal(initial.w,offline?3840:1920)
  assert.equal(initial.scroll,width)
  assert.equal(initial.url,'#A01/dusk')
  await page.locator('#compare').click()
  await image()
  const box=await page.locator('#range').boundingBox()
  await page.mouse.move(box.x+box.width*.5,box.y+box.height*.42)
  await page.mouse.down()
  await page.mouse.move(box.x+box.width*.35,box.y+box.height*.42,{steps:3})
  await page.mouse.up()
  assert.ok(Math.abs(Number(await page.locator('#range').inputValue())-35)<5)
  assert.ok(await page.locator('#secondary').isVisible())
  await photo('split')
  await page.locator('#modes button').nth(0).click()
  await image()
  await page.locator('#next').click()
  await image()
  assert.equal(await page.locator('#num').textContent(),'A02')
  await page.locator('#zoom').click()
  assert.equal(await page.locator('#viewport').evaluate(el=>el.classList.contains('zoomed')),true)
  await page.locator('#zoom').click()
  await page.locator('#indexBtn:visible,#compactIndex:visible').click()
  await page.locator('#query').fill('C05')
  await photo('search')
  await page.locator('#grid button').click()
  await image()
  assert.match(await page.locator('#live').getAttribute('href'),/#C05$/)
  await page.locator('#expand').click()
  await page.keyboard.press('Escape')
  if(!partial){
    await page.goto(local+'#A05/night')
    await image()
    await page.waitForFunction(()=>document.querySelector('#primary').src.includes('night/A05'))
    await page.locator('#modes button').last().click()
    await image()
    assert.match(page.url(),/A05\/snow$/)
    await photo('snow')
    if(width>=900||width===390){
      await page.locator('#tour').click()
      await page.waitForFunction(()=>document.querySelector('#loading')?.hidden,null,{timeout:45000})
      await photo('sphere')
      assert.equal(await page.locator('#return').getAttribute('href'),'index.html#A05')
      await page.locator('#return').click()
      await image()
      await page.goto(local+'#sunset')
      await page.waitForFunction(()=>document.querySelector('#primary').src.includes('hero/sunset'))
      await image()
      assert.equal(await page.locator('#primary').evaluate(e=>e.naturalWidth),offline?5840:2432)
      await photo('hero')
      assert.ok(await page.locator('#compare').isHidden())
    }
    assert.deepEqual(errors,[])
  }
  stats.push({width,initial,errors:errors.slice(0,3)})
  console.log(width,initial.title,initial.w,initial.requests,errors.length)
  await context.close()
 }
 await writeFile(out+'/report.json',JSON.stringify(stats,null,2))
}finally{await browser.close()}
// The CLI has awaited all browser contexts, the report and the browser process.
// Some Chromium builds keep a background timeout alive after rendering WebGL.
process.exit(0)
