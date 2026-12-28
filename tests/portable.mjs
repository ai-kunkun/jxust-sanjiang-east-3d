// Test the optional 4K files alongside the standalone file:// player.
// Run after npm run package and place a copy of each master in offline/.
// MASTERS may point to a different directory for the file selection checks.
import {launch,out} from './browser-util.mjs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdir,readFile,stat} from 'node:fs/promises'
import assert from 'node:assert/strict'
import data from '../data/films.json' with {type:'json'}

const pageURL=pathToFileURL(resolve('offline/films.html')).href
const films=process.env.FILM_PREVIEW?data.filter(d=>d.id===process.env.FILM_PREVIEW):data
const browser=await launch()
await mkdir(out,{recursive:true})

async function check(width,height){
 const context=await browser.newContext({offline:true,isMobile:width<600,hasTouch:width<600,viewport:{width,height}})
 const page=await context.newPage()
 page.setDefaultTimeout(105000)
 const changes=[],errors=[]
 page.on('request',r=>{if(/^https?:/.test(r.url()))changes.push(r.url())})
 page.on('pageerror',e=>errors.push(e.message))
 await page.goto(pageURL+'#'+films[0].id+'/15.45')
 await page.waitForFunction(()=>[...document.images].every(im=>im.complete&&im.naturalWidth))
 assert.equal(await page.locator('.choice').count(),films.length)
 assert.equal(await page.locator('#chapters button').count(),films[0].chapters.length)
 assert.equal(await page.evaluate(()=>document.querySelector('video').currentSrc),'')
 assert.ok(await page.isVisible('#choose'))
 assert.ok(await page.evaluate(()=>document.body.scrollWidth<=window.innerWidth))
 await page.screenshot({path:out+'/'+width+'-portable.jpg',fullPage:true,type:'jpeg',quality:90})
 const live=new URL(await page.getAttribute('#live','href'))
 assert.equal(live.protocol,'file:')
 assert.ok(live.pathname.endsWith('/offline/detail.html'))
 assert.equal(live.searchParams.get('viewer'),'local')
 assert.equal(live.searchParams.get('t'),'15.45')
 await page.click('#share')
 await page.waitForSelector('#message')
 if(await page.isVisible('#copyURL'))assert.match(await page.inputValue('#copyURL'),/^https:\/\/ai-kunkun\.github\.io\//)
 if(width>600){
    await page.setInputFiles('#pick',resolve('offline/index.html'))
    assert.match(await page.innerText('#message'),/不符/)
    for(const [idx,item] of films.entries()){
      const name='JXUST-'+item.id[0].toUpperCase()+item.id.slice(1)+'-4K.mp4'
      const local=resolve('offline',name),file=resolve(process.env.MASTERS||'offline',name)
      assert.equal((await stat(file)).size,JSON.parse(await readFile('assets/films/'+item.id+'.json')).master.bytes)
      await page.click('#list button:nth-child('+(idx+1)+')')
      await page.click('#chapters button:nth-child(3)')
      const start=item.chapters[2][0]
      for(const pick of [false,true]){
         if(!pick&&!(await stat(local).catch(()=>false)))continue
         if(pick){
           await page.setInputFiles('#pick',file)
           await page.waitForSelector('#cover')
           await page.click('#chapters button:nth-child(3)')
         }
         await page.click('#cover')
         await page.waitForFunction(([manual,s])=>{
            const video=document.querySelector('#video')
            return video.currentSrc.startsWith(manual?'blob:':'file:')&&!video.seeking&&video.currentTime>s+.025&&video.readyState>=2&&video.videoWidth===3840
         },[pick,start])
         const state=await page.evaluate(()=>{
            const v=document.querySelector('video')
            v.pause();return [v.duration,v.currentTime,v.muted,v.videoHeight]
         })
         assert.ok(Math.abs(state[0]-item.length)<.08&&state[1]<start+3&&!state[2]&&state[3]===2160)
         console.log('PASS',item.id,pick?'manual':'sibling',state)
      }
    }
    const position=new URL(await page.getAttribute('#live','href'))
    assert.equal(position.searchParams.get('line'),films.at(-1).id==='lake'?'lake':null)
    if(process.env.CHECK_RETURN){
      position.searchParams.set('qa','1')
      await page.goto(position.href,{waitUntil:'domcontentloaded'})
      await page.waitForFunction(()=>window.tour&&tour.get().paused)
      await page.waitForSelector('#load',{state:'hidden'})
      await page.click('#guide')
      const back=new URL(await page.locator('#watch').evaluate(x=>x.href))
      assert.equal(back.pathname,new URL(pageURL).pathname)
      assert.ok(back.hash.startsWith('#'+films.at(-1).id+'/'))
      assert.ok(Math.abs(+back.hash.split('/')[1]-Number(position.searchParams.get('t')))<.02)
      console.log('PASS offline camera and return',back.hash)
    }
 }
 assert.deepEqual(changes,[])
 assert.deepEqual(errors,[])
 console.log('Offline OK',width,'no HTTP requests')
 await context.close()
}
try{await check(390,844);await check(1440,900)}finally{await browser.close()}
