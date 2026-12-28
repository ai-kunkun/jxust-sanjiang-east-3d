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
  // Large scenes can take several seconds per frame in SwiftShader.
  // Keep precision and all transition checks identical to the GPU run.
  if(process.env.SOFTWARE)page.setDefaultTimeout(180000)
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
  const sphere=await page.evaluate(async()=>{
    const jpg=await tour.pano()
    const im=new Image()
    im.src=jpg
    await im.decode()
    const w=im.width,h=im.height,canvas=document.createElement('canvas')
    canvas.width=w;canvas.height=h
    const g=canvas.getContext('2d',{willReadFrequently:true})
    g.drawImage(im,0,0)
    function deviation(left,top,right,bottom){
      const a=g.getImageData(left*w,top*h,(right-left)*w,(bottom-top)*h).data
      let sum=0,square=0
      for(let i=1;i<a.length;i+=4){sum+=a[i];square+=a[i]**2}
      return Math.sqrt(4*square/a.length-(4*sum/a.length)**2)
    }
    return {w,h,shore:deviation(.495,.518,.545,.546),down:deviation(.487,.706,.515,.793)}
  })
  console.log('Panorama',name,sphere)
  assert.equal(sphere.w,sphere.h*2)
  assert.ok(sphere.w>=2048&&sphere.shore>8&&sphere.down<21)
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
    try{
       await page.waitForFunction(z=>tour.get().p[2]<z-.65,z)
    }catch(e){
       const info=await page.evaluate(()=>({focus:document.activeElement?.outerHTML.slice(0,110),hidden:document.hidden,
        dialog:document.querySelector('dialog[open]')?.id,p:tour.get().p,fps:tour.get().perf.fps,mode:tour.get().mode}))
       console.log('Walk check',z,info,errors)
       throw e
    }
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
  results.push({name,gl,loadTime,timings,sphere,names,errors})
  console.log('PASS',name)
  await context.close()
}
try{
  await run('desktop',1440,810)
  if(!process.argv.includes('--smoke'))await run('touch',390,844,true)
  if(process.argv.includes('--offline'))await run('offline',1240,765,false,true)
  await writeFile(resolve(out,'detail.json'),JSON.stringify(results,null,2))
}finally{await browser.close()}
