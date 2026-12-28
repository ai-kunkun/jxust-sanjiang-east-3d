/**
 * Exercise the real build. With no TOUR_URL, open a temporary loopback server.
 * Pass --offline to exercise both file:// bundles with the network turned off.
 */
import { launch,load,out } from './browser-util.mjs'
import { once } from 'node:events'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync,readFileSync} from 'node:fs'
import {resolve,join} from 'node:path'
import assert from 'node:assert/strict'

const skipFull=process.argv.includes('--smoke')
const names=['walk','fly','panorama','flight','ride']
const data=JSON.parse(readFileSync('data/world.json'))
const places=JSON.parse(readFileSync('data/places.json')).concat(data.markers)
const query='?qa=1'
let base=process.env.TOUR_URL,server
if(!base){
 process.env.PORT='0'
 server=(await import('../scripts/serve.mjs')).server
 if(!server.listening)await once(server,'listening')
 base='http://127.0.0.1:'+server.address().port+'/jxust-sanjiang-east-3d/'
}
const session=await launch()
const report=[]
mkdirSync(out,{recursive:true})

async function open(label,width,height,touch,path='',file=''){
 const offline=Boolean(file)
 const address=offline?pathToFileURL(resolve('offline',file)).href+query:base+path+query
 const {page,errors,loadTime,gl,context}=await load(session,width,height,touch,address,offline)
 page.setDefaultTimeout(process.env.SOFTWARE?180000:12000)
 const get=()=>page.evaluate(()=>window.tour.get())
 const act=(name,v)=>page.evaluate(([n,value])=>{tour[n](value)},[name,v])
 const shot=async tag=>page.screenshot({path:join(out,label+'-'+tag+'.jpg'),quality:91})
 const wait=(name,value)=>page.waitForFunction(([k,v])=>tour.get()[k]===v,[name,value])
 const mode=name=>wait('mode',name)
 const clean=async()=>{
   const data=await get()
   assert.ok(names.includes(data.mode))
   assert.ok(data.perf.draws>18&&data.perf.triangles>190000)
   assert.ok((await page.evaluate(()=>tour.snapshot().length))>10000,'unexpected blank render')
   const requests=await page.evaluate(()=>performance.getEntriesByType('resource').map(e=>e.name.split('?')[0]).filter(s=>s.startsWith('http')))
   if(offline)assert.deepEqual(requests,[])
   else assert.ok(requests.every(s=>s.startsWith(base)),JSON.stringify(requests))
   assert.deepEqual(errors,[],errors.join('\n').slice(0,800))
   report.push({label,width,height,touch,loadTime,gl,stats:data.perf,requests:requests.length,errors:errors.length})
   console.log('PASS',label,'network resources',requests.length,'errors',errors.length)
   await context.close()
 }
 return {page,errors,get,act,shot,wait,mode,clean}
}

async function basic(){
 const {page,get,act,shot,wait,mode,clean}=await open('desktop',1440,900,false)
 await mode('walk')
 assert.equal((await get()).id,'gate')
 await shot('entrance')
 const start=(await get()).p
 await page.keyboard.down('w')
 await page.waitForFunction(z=>tour.get().p[2]<z-.45,start[2])
 await page.keyboard.up('w')
 const q0=(await get()).q
 await page.mouse.move(637,363);await page.mouse.down()
 await page.mouse.move(814,400,{steps:5});await page.mouse.up()
 await page.waitForFunction(q=>Math.abs(tour.get().q[1]-q[1])>.02,q0)
 await page.keyboard.press('f');await mode('fly')
 const y=(await get()).p[1]
 await page.keyboard.down('e')
 await page.waitForFunction(value=>tour.get().p[1]>value+1.1,y)
 await page.keyboard.up('e')
 await page.click('#mini')
 assert.equal(await page.locator('#placeList button').count(),places.length)
 await shot('map')
 await page.click('#plus')
 await page.click('#locate')
 const plan=await page.locator('#plan').boundingBox()
 await page.mouse.click(plan.x+plan.width*.392,plan.y+plan.height*.664)
 await mode('walk')
 const old=(await get()).p
 assert.ok(Math.hypot(old[0]-start[0],old[2]-start[2])>10)
 await page.keyboard.press('m')
 await page.fill('#search','正茂园12号楼')
 await page.click('button[data-spot="zhengmao-12"]');await wait('id','zhengmao-12')
 await page.click('#place')
 await page.fill('#search','拱桥')
 await page.press('#search','Enter');await wait('id','bridge')
 await page.waitForSelector('#mapDialog',{state:'hidden'})
 await page.click('#weather');await page.click('[data-sky=dusk]')
 await page.waitForFunction(()=>tour.get().climate.dusk>.89)
 await shot('bridge')
 await page.click('#sound');await wait('music',true)
 await page.waitForFunction(()=>tour.get().musicTime>.08)
 await page.click('#sound');await wait('music',false)
 if(!skipFull){
    for(const p of places){
      await act('go',p.id)
      const state=await get()
      assert.equal(state.id,p.id)
      assert.ok(state.p.every(Number.isFinite)&&state.q.every(Number.isFinite))
      assert.ok(Math.hypot(state.p[0]-p.p[0],state.p[2]-p.p[2])<.05,p.name)
    }
    await act('go','gate')
    for(const key of ['rain','night','snow','dusk','day']){
      await act('sky',key)
      assert.equal((await get()).weather,key)
      await shot(key)
    }
    await page.keyboard.press('v');await mode('panorama')
    const initial=(await get()).q
    await page.waitForFunction(q=>Math.abs(tour.get().q[1]-q[1])>.009,initial)
    await page.mouse.dblclick(715,427)
    const downloadTimeout=process.env.SOFTWARE?120000:45000
    const [dl]=await Promise.all([page.waitForEvent('download',{timeout:downloadTimeout}),page.click('#capture')])
    await dl.saveAs(join(out,'pano.jpg'))
    assert.ok(dl.suggestedFilename().endsWith('.jpg'))
    const dims=await page.evaluate(async jpeg=>{
       const i=new Image()
       i.src='data:image/jpeg;base64,'+jpeg
       await i.decode()
       return [i.width,i.height]
    },readFileSync(join(out,'pano.jpg')).toString('base64'))
    assert.deepEqual(dims,[4096,2048])
    await page.click('#panoExit');await mode('walk')
    await page.keyboard.press('h');await page.waitForSelector('#show')
    await page.click('#show')
    await page.click('#guide')
    await page.selectOption('#quality','low')
    await page.click('#record')
    await page.waitForTimeout(430);await page.click('#guide')
    const [track]=await Promise.all([page.waitForEvent('download'),page.click('#record')])
    await track.saveAs(join(out,'path.json'))
    const clip=JSON.parse(readFileSync(join(out,'path.json')))
    assert.ok(clip.frames.length>2&&clip.frames.length<=360)
    assert.ok(clip.frames.every(a=>a.length===8&&a.every(Number.isFinite)))
    assert.equal((await get()).perf.tier,0)
    await act('quality','high')
    assert.equal((await get()).perf.tier,2)
 }
 await page.keyboard.press('t');await mode('flight')
 await page.waitForFunction(()=>tour.get().clock>.004)
 await page.click('#pause');await wait('paused',true)
 await act('seek',.75)
 await shot('sunset')
 await page.click('#restart');await wait('paused',false)
 assert.ok((await get()).clock<.12)
 await page.click('#leave');await mode('fly')
 await page.click('button[data-mode=ride]');await mode('ride')
 await page.click('#pause');await wait('paused',true)
 await page.keyboard.press('c');await wait('tail',true)
 await page.click('#reverse');await wait('rideDirection',-1)
 await page.click('#mini');await page.click('[data-line=lake]')
 await page.click('[data-spot=library]');await wait('lineId','lake')
 await page.click('#speed')
 await page.click('#leave');await mode('fly')
 await page.click('#home');await wait('id','gate')
 assert.ok(page.url().endsWith('#gate'))
 await clean()
}
async function mobile(){
 const {page,get,mode,shot,wait,clean}=await open('phone',390,844,true)
 await shot('portrait')
 await page.tap('#mini')
 await page.tap('[data-spot=library]');await wait('id','library')
 await page.tap('[data-mode=fly]');await mode('fly')
 const {p}=await get()
 const stick=await page.locator('#joy').boundingBox()
 const cdp=await page.context().newCDPSession(page)
 const press=(type,x,y)=>cdp.send('Input.dispatchTouchEvent',{type,touchPoints:x===undefined?[]:[{x,y}]})
 await press('touchStart',stick.x+stick.width*.5,stick.y+stick.height*.5)
 await press('touchMove',stick.x+stick.width*.5,stick.y+stick.height*.09)
 await page.waitForFunction(z=>Math.abs(tour.get().p[2]-z)>2,p[2])
 await press('touchEnd')
 const elev=await page.locator('[data-key=KeyE]').boundingBox()
 await press('touchStart',elev.x+9,elev.y+9)
 await page.waitForFunction(y=>tour.get().p[1]>y+2,p[1])
 await press('touchEnd')
 await page.tap('#weather');await page.tap('[data-sky=snow]')
 await wait('weather','snow')
 await page.setViewportSize({width:844,height:390})
 await page.waitForFunction(()=>tour.get().ratio>2)
 await shot('landscape')
 await page.tap('#guide');await page.tap('#resetPos');await wait('id','gate')
 await page.tap('[data-mode=ride]');await mode('ride')
 await page.tap('#pause');await wait('paused',true)
 await shot('ride')
 await page.setViewportSize({width:360,height:740})
 await page.tap('#mini');await page.tap('[data-line=lake]');await wait('lineId','lake')
 await shot('map');await page.tap('#mapDialog [data-close]')
 await page.tap('#leave');await mode('fly')
 await clean()
}

async function entrance(label,ride,file=''){
 const {page,act,mode,get,wait,shot,clean}=await open(label,1152,720,false,ride?'coaster/':'',file)
 await mode(ride?'ride':'walk')
 if(ride){
   for(const [n,k] of [[.12,'spring'],[.34,'rain'],[.59,'autumn'],[.91,'snow']]){
     await act('seek',n)
     assert.ok((await get()).climate[k]>.7)
     await shot(k)
   }
   await page.click('#restart')
 }else{
   await act('go','lake')
   await act('sky','dusk')
   await shot('lake')
 }
 await page.click('#sound');await wait('music',true)
 await page.waitForFunction(()=>tour.get().musicTime>.1)
 await clean()
}

try {
 await basic()
 await mobile()
 await entrance('coaster',true)
 if(process.argv.includes('--offline')){
   await entrance('offline-campus',false,'east.html')
   await entrance('offline-coaster',true,'coaster.html')
 }
 writeFileSync(join(out,'browser.json'),JSON.stringify(report,null,2)+'\n')
 console.log('PASS',report.length,'browser contexts.',places.length,'landmarks available.')
}finally{
 await session.close()
 server?.close()
}
