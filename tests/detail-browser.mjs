import {launch,load,url,out} from './browser-util.mjs'
import {mkdir,writeFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
const browser=await launch()
await mkdir(out,{recursive:true})
const results=[]
async function run(name,width,height,mobile=false,offline=false){
  const source=(offline?pathToFileURL(resolve('offline/detail.html')).href:url+'detail/')+'?qa=1'
  const {page,errors,context,loadTime,gl}=await load(browser,width,height,mobile,source,offline)
  const title=tag=>resolve(out,name+'-'+tag+'.jpg')
  const state=()=>page.evaluate(()=>tour.get())
  const shot=async tag=>{
    await page.screenshot({path:title(tag),quality:88})
    const el=await page.evaluate(()=>['#edition','#home','#guide','#dock','#player','#locator'].map(q=>{
      const {left,width,right,bottom}=document.querySelector(q).getBoundingClientRect()
      return {q,left,width,right,bottom}
    }))
    for(const {q,left,width,right,bottom} of el)if(width)assert.ok(left>=-2&&right<=page.viewportSize().width+2&&bottom<=page.viewportSize().height+2,tag+q+JSON.stringify(el))
  }
  const tap=q=>mobile?page.tap(q):page.click(q)
  const wait=(prop,val)=>page.waitForFunction(([k,v])=>tour.get()[k]===v,[prop,val])
  const initial=await state()
  assert.equal(initial.id,'A01')
  assert.equal(initial.mode,'fly')
  assert.equal(initial.weather,'afterglow')
  assert.ok(initial.perf.triangles>50000)
  assert.equal(await page.locator('#edition').textContent(),'轻量版')
  const names=await page.evaluate(()=>performance.getEntriesByType('resource').filter(i=>i.name.startsWith('http')).map(i=>i.name))
  if(offline)assert.equal(names.length,0)
  else{
    for(const n of ['nursery.bin','atelier.bin','survey.bin','inscription.webp'])assert.ok(names.some(path=>path.endsWith(n)))
    assert.ok(!names.some(path=>path.endsWith('east.bin')))
  }
  await shot('arrival')
  const timings=await page.evaluate(async period=>{
    const start=performance.now(),first=tour.get().perf.frames
    let now=start
    while(now-start<period)now=await new Promise(requestAnimationFrame)
    const s=tour.get().perf
    return {ms:Math.round(now-start),rendered:s.frames-first,actualFPS:+((s.frames-first)*1000/(now-start)).toFixed(2),...s}
  },offline?1350:5700)
  console.log('Frame sample',name,JSON.stringify(timings))
  await tap('#mini')
  assert.equal(await page.locator('#placeList button').count(),124)
  await page.fill('#search','C07')
  await shot('search')
  await tap('[data-spot="C07"]')
  await wait('id','C07')
  await tap('#weather');await tap('[data-sky=snow]')
  await wait('weather','snow')
  await page.waitForFunction(()=>tour.get().climate.snow>.6)
  await shot('winter')
  await tap('#guide');await tap('#resetPos')
  await wait('id','gate');await wait('mode','walk')
  await page.waitForFunction(()=>tour.get().climate.snow<.1)
  if(!mobile){
    const z=(await state()).p[2]
    await page.keyboard.down('w')
    await page.waitForFunction(z=>tour.get().p[2]<z-.65,z)
    await page.keyboard.up('w')
    await page.keyboard.press('f');await wait('mode','fly')
  }
  await tap('#home');await wait('id','A01')
  await tap('[data-mode=panorama]');await wait('mode','panorama')
  await shot('pano')
  await tap('#panoExit')
  if(mobile)await page.setViewportSize({width:844,height:390})
  await tap('[data-mode=flight]');await wait('mode','flight')
  await page.waitForFunction(()=>tour.get().clock>.001)
  await tap('#pause')
  await page.evaluate(()=>tour.seek(16/60))
  assert.match(await page.locator('#playName').textContent(),/东湖/)
  await shot('flight')
  await tap('#leave')
  await tap('[data-mode=ride]');await wait('mode','ride')
  await page.evaluate(()=>tour.seek(.63))
  await shot('ride')
  await tap('#view');await wait('tail',true)
  await tap('#reverse');await wait('rideDirection',-1)
  await tap('#leave')
  if(mobile){
    await page.setViewportSize({width:320,height:655})
    await tap('#home')
    await shot('small')
  }
  await tap('#sound')
  await page.waitForFunction(()=>tour.get().musicTime>.1)
  await tap('#sound')
  assert.deepEqual(errors,[])
  results.push({name,gl,loadTime,timings,names,errors})
  console.log('PASS',name)
  await context.close()
}
try{
  await run('desktop',1440,810)
  if(!process.argv.includes('--smoke'))await run('touch',390,844,true)
  if(process.argv.includes('--offline'))await run('offline',1240,765,false,true)
  await writeFile(resolve(out,'detail.json'),JSON.stringify(results,null,2))
}finally{await browser.close()}
