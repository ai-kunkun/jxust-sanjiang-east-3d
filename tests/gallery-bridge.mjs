// Visit both directions. Never charge a WebGL visitor for a gallery download.
import assert from 'node:assert/strict'
import {mkdir,writeFile} from 'node:fs/promises'
import {launch,load,url,out} from './browser-util.mjs'

const reports=[]
const browser=await launch()
await mkdir(out,{recursive:true})
try {
 for(const [width,height] of [[1440,900],[390,844],[844,390]]){
   const {page,context,errors}=await load(browser,width,height,width!==1440,url+'detail/?qa=1&weather=snow#A05')
   assert.deepEqual(await page.evaluate(()=>[tour.get().id,tour.get().weather]),['A05','snow'])
   const images=await page.evaluate(()=>performance.getEntriesByType('resource').filter(r=>r.name.includes('/gallery/')).length)
   assert.equal(images,0)
   assert.ok(await page.locator('#cinema').isVisible())
   assert.equal(await page.locator('#cinema').evaluate(a=>a.pathname),new URL('films/',url).pathname)
   await page.screenshot({path:out+'/'+width+'-webgl.jpg',quality:85})
   const hash=await page.locator('#showcase').evaluate(el=>el.hash)
   assert.equal(hash,'#A05/snow')
   await page.locator('#showcase').click({timeout:process.env.SOFTWARE?120000:12000})
   await page.waitForFunction(()=>document.querySelector('#primary')?.naturalWidth===1920)
   assert.match(page.url(),/gallery\/#A05\/snow$/)
   assert.ok((await page.locator('#primary').getAttribute('src')).endsWith('snow/A05.webp'))
   await page.screenshot({path:out+'/'+width+'-gallery.jpg',quality:85})
   await page.locator('#live').click()
   await page.waitForURL(/detail\/\?weather=snow#A05$/)
   await page.waitForSelector('#load',{state:'hidden',timeout:65000})
   assert.match(await page.locator('#placeLabel').textContent(),/A05/)
   assert.match(await page.locator('#weather').textContent(),/雪/)
   assert.deepEqual(errors,[])
   reports.push({width,hash,imagesBeforeClick:images})
   console.log('PASS',width,'detail / gallery / detail',hash)
   await context.close()
 }
 const context=await browser.newContext({viewport:{width:390,height:844},isMobile:true})
 await context.addInitScript(()=>{
    const get=HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext=function(type,...args){
       return type.startsWith('webgl')?null:get.call(this,type,...args)
    }
 })
 const page=await context.newPage()
 await page.goto(url)
 await page.locator('#galleryFallback').waitFor()
 await page.locator('#filmFallback').waitFor()
 assert.match(await page.locator('#status').textContent(),/WebGL/)
 await page.screenshot({path:out+'/fallback.jpg',quality:87})
 await page.locator('#galleryFallback').click()
 await page.waitForFunction(()=>document.querySelector('#primary')?.naturalWidth===1920)
 assert.match(page.url(),/gallery\//)
 console.log('PASS no WebGL to 2D gallery')
 await context.close()
 await writeFile(out+'/bridge.json',JSON.stringify(reports))
}finally{await browser.close()}
