// Exercise movie-to-camera links on the actual WebGL scene, including the short line.
import {launch,load,url,out} from './browser-util.mjs'
import {mkdir} from 'node:fs/promises'
import assert from 'node:assert/strict'
import data from '../data/films.json' with {type:'json'}

const browser=await launch()
await mkdir(out,{recursive:true})
try{
 for(const [index,movie] of data.entries()){
   const s=[17.25,76.5,42.75][index]
   const link=new URL('detail/'+movie.live,url)
   link.searchParams.set('t',s.toFixed(2))
   link.searchParams.set('qa','1')
   const phone=index===1
   const {page,context,errors}=await load(browser,phone?390:1240,phone?844:730,phone,link.href)
   const get=()=>page.evaluate(()=>tour.get())
   const state=await get()
   assert.equal(state.mode,movie.id==='flight'?'flight':'ride')
   assert.equal(state.lineId,movie.id==='lake'?'lake':'main')
   assert.equal(state.paused,true)
   assert.ok(Math.abs(state.clock*movie.length-s)<.001)
   assert.equal(state.music,false)
   assert.ok(state.p.every(Number.isFinite))
   const open=new URL(await page.locator('#cinema').evaluate(el=>el.href))
   assert.equal(open.pathname,new URL('films/',url).pathname)
   assert.equal(open.hash,'#'+movie.id+'/'+s.toFixed(2))
   await page.screenshot({path:out+'/'+movie.id+'-frame.jpg',quality:88})
   const skip=await page.evaluate(()=>performance.getEntriesByType('resource').filter(r=>/\/(films|gallery)\/|\.(mp4|webm|mp3)$/.test(r.name)).map(r=>r.name))
   assert.deepEqual(skip,[])
   await page.click('#guide')
   const back=new URL(await page.locator('#watch').evaluate(x=>x.href))
   assert.equal(back.pathname,new URL('films/',url).pathname)
   assert.equal(back.hash,'#'+movie.id+'/'+s.toFixed(2))
   await page.screenshot({path:out+'/'+movie.id+'-menu.jpg',quality:85})
   await page.click('#manual [data-close]')
   await page.click('#pause')
   await page.waitForFunction(before=>tour.get().clock>before,state.clock)
   await page.click('#leave')
   await page.waitForFunction(()=>tour.get().mode==='fly')
   assert.equal(new URL(page.url()).searchParams.has('t'),false)
   assert.deepEqual(errors,[])
   console.log('PASS camera handoff',movie.id,s,'paused on frame, clock resumed')
   await context.close()
 }
}finally{await browser.close()}
