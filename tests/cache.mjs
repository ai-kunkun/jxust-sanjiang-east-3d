// Integration check for a first visit, a cached visit, a rate-limited host
// and real offline re-navigation. The failure injection is local only.
import assert from 'node:assert/strict'
import { once } from 'node:events'
import { launch,load } from './browser-util.mjs'
import { writeFile,mkdir } from 'node:fs/promises'
import { resolve } from 'node:path'
const to=process.env.OUT||'.tmp'
await mkdir(to,{recursive:true})
let server,limited=false
const requests=[]
let base=process.env.TOUR_URL
if(!base){
 process.env.PORT='0'
 ;({server}=await import('../scripts/serve.mjs'))
 if(!server.listening)await once(server,'listening')
 base='http://127.0.0.1:'+server.address().port+'/jxust-sanjiang-east-3d/'
 const [handle]=server.listeners('request')
 server.removeListener('request',handle)
 server.on('request',(req,res)=>{
    requests.push(req.url)
    if(limited){res.writeHead(429,{'Cache-Control':'no-store'});res.end('Simulated rate limit');return}
    handle(req,res)
 })
}
const browser=await launch()
try {
 const {page,context,errors,loadTime,gl}=await load(browser,1248,702,false,base+'?qa=1')
 const ready=()=>page.waitForFunction(()=>document.querySelector('#cacheState')?.dataset.ready==='true'&&!!window.tour,null,{timeout:60000})
 const metrics=(surface=page)=>surface.evaluate(()=>[...performance.getEntriesByType('navigation'),...performance.getEntriesByType('resource')].filter(r=>/^https?:/.test(r.name)).map(r=>({path:r.name.split('/').pop(),transfer:r.transferSize,encoded:r.encodedBodySize,decoded:r.decodedBodySize,sw:r.workerStart>0})))
 await ready()
 const cold=await metrics()
 const inventory=()=>page.evaluate(async()=>{
    const name=(await caches.keys()).find(n=>n.endsWith(window.CAMPUS.revision))
    return (await (await caches.open(name)).keys()).map(k=>new URL(k.url).pathname)
 })
 const files=await inventory()
 assert.ok(files.some(s=>s.endsWith('east.bin')))
 assert.ok(files.every(s=>!s.endsWith('atelier.bin')&&!s.endsWith('nursery.bin')&&!s.endsWith('survey.bin')))
 assert.ok(files.every(s=>!s.includes('.mp3')&&s.startsWith(new URL(base).pathname)))
 assert.ok((await page.evaluate(()=>navigator.serviceWorker.controller.scriptURL))===base+'sw.js')
 console.log('First visit',cold,'cached',files,'local requests',requests)
 const count=requests.length
 await page.reload({waitUntil:'domcontentloaded'})
 await ready()
 const warm=await metrics()
 console.log('Repeat',warm,'extra requests',requests.slice(count))
 assert.ok(warm.some(r=>r.sw&&r.path.endsWith('east.bin')))
 assert.ok(warm.every(r=>!r.path.endsWith('.bin')||r.transfer===0))
 assert.ok(!requests.slice(count).some(p=>p.endsWith('.bin')))
 await page.waitForSelector('#load',{state:'hidden'})
 await page.click('#sound')
 await page.waitForFunction(()=>tour.get().musicTime>.15)
 assert.ok((await inventory()).some(s=>s.endsWith('.mp3')))
 await page.click('[data-mode=ride]')
 await page.click('#pause')
 await page.waitForFunction(()=>tour.get().paused&&!tour.get().music&&tour.get().listening)
 await page.locator('#seek').evaluate(el=>{el.value=6300;el.dispatchEvent(new Event('input'))})
 await page.waitForFunction(()=>Math.abs(tour.get().musicTime-75.6)<.8)
 await page.click('#pause')
 await page.waitForFunction(()=>tour.get().music)
 await page.click('#mini')
 await page.waitForFunction(()=>!tour.get().music)
 await page.click('#mapDialog [data-close]')
 await page.waitForFunction(()=>tour.get().music)
 await page.click('#sound')
 const reload=async (entry,id,mode)=>{
    const response=await page.goto(base+entry,{waitUntil:'domcontentloaded',timeout:80000})
    assert.equal(response.status(),200)
    assert.ok(response.fromServiceWorker())
    await ready()
    const data=await page.evaluate(()=>tour.get())
    if(id)assert.equal(data.id,id)
    assert.equal(data.mode,mode)
    const shot=await page.evaluate(()=>tour.snapshot())
    assert.ok(shot.length>12000)
 }
 await reload('detail/?qa=1','A01','fly')
 const extended=await metrics(),both=await inventory()
 for(const item of ['atelier.bin','nursery.bin','survey.bin','east.bin','.mp3']){
    assert.ok(both.some(s=>s.endsWith(item)),item+' in cache')
 }
 console.log('Detail upgrade',extended)
 if(server){
   limited=true
   const index=requests.length
   await reload('?qa=1&retry=1#plaza','plaza','fly')
   assert.ok(requests.slice(index).some(s=>s.includes('?qa=1')))
   await reload('detail/?qa=1&retry=1#E08','E08','fly')
   console.log('Simulated 429 fallback passed')
 }
 await context.setOffline(true)
 await reload('coaster/?qa=1',null,'ride')
 await page.waitForSelector('#load',{state:'hidden'})
 await page.click('#sound')
 await page.waitForFunction(()=>tour.get().music&&tour.get().musicTime>.1)
 await reload('?qa=1#lawn','lawn','walk')
 await reload('detail/?qa=1#C07','C07','fly')
 console.log('Offline navigation, cached audio and all three entrances passed')
 assert.deepEqual(errors,[])
 const sum=(a,k)=>a.reduce((s,r)=>s+r[k],0)
 if(server)limited=false
 // Measure a clean profile without a background tab consuming GPU memory.
 await context.close()
 const direct=await load(browser,1280,720,false,base+'detail/?qa=1')
 await direct.page.waitForFunction(()=>document.querySelector('#cacheState')?.dataset.ready==='true',{},{timeout:60000})
 const hdCold=await metrics(direct.page)
 assert.ok(hdCold.some(s=>s.path.endsWith('atelier.bin')&&s.transfer>0))
 assert.ok(hdCold.every(s=>!s.path.endsWith('east.bin')&&!s.path.endsWith('.mp3')))
 await direct.page.reload({waitUntil:'domcontentloaded'})
 await direct.page.waitForFunction(()=>document.querySelector('#cacheState')?.dataset.ready==='true'&&!!window.tour,null,{timeout:60000})
 const hdWarm=await metrics(direct.page)
 assert.ok(hdWarm.every(r=>!r.path.endsWith('.bin')||r.transfer===0))
 assert.deepEqual(direct.errors,[])
 await direct.context.close()
 const report={base,loadTime,gl,cold,warm,extended,hdCold,hdWarm,detailLoadTime:direct.loadTime,
  detailColdTransfer:sum(hdCold,'transfer'),detailWarmTransfer:sum(hdWarm,'transfer'),coldTransfer:sum(cold,'transfer'),warmTransfer:sum(warm,'transfer'),coldDecoded:sum(cold,'decoded'),files,offline:true,rateLimited:!!server}
 console.log('Transferred light (cold, warm), V08 (cold, warm)',report.coldTransfer,report.warmTransfer,report.detailColdTransfer,report.detailWarmTransfer)
 await writeFile(resolve(to,'cache.json'),JSON.stringify(report,null,2))
} finally {
 await browser.close()
 if(server)server.close()
}
