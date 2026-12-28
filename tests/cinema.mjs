// Run with npm start in another terminal. No video is requested on entry.
import {launch,url,out} from './browser-util.mjs'
import {mkdir,writeFile} from 'node:fs/promises'
import assert from 'node:assert/strict'
import data from '../data/films.json' with {type:'json'}
const browser=await launch()
const logs=[]
const clips=process.env.FILM_PREVIEW?data.filter(d=>d.id===process.env.FILM_PREVIEW):data
await mkdir(out,{recursive:true})

async function view(width,height,full){
 const phone=width<=844
 const context=await browser.newContext({viewport:{width,height},isMobile:phone,hasTouch:phone,deviceScaleFactor:1})
 const page=await context.newPage()
 const media=[],errors=[]
 page.on('pageerror',err=>errors.push(err.message))
 page.on('request',r=>{if(/\.(webm|mp4)(\?|$)/.test(r.url()))media.push(r.url().split('/').pop())})
 page.setDefaultTimeout(90000)
 const click=sel=>phone?page.tap(sel):page.click(sel)
 const shot=tag=>page.screenshot({path:out+'/'+width+'-'+tag+'.jpg',type:'jpeg',quality:88,fullPage:true})
 const check=async()=>{
   await page.waitForFunction(()=>[...document.images].every(x=>x.complete&&x.naturalWidth>0))
   const bounds=await page.evaluate(()=>[document.body.scrollWidth,document.documentElement.scrollWidth,...Array.from(document.querySelectorAll('button,a,header,aside'),e=>e.getBoundingClientRect().right)])
   assert.ok(bounds.every(x=>x<=width+1),'Overflow on '+width+': '+Math.max(...bounds))
 }
 const cue=clips[0].chapters[3][0]
 await page.goto(url+'films/#'+clips[0].id+'/5.05',{waitUntil:'domcontentloaded'})
 await page.locator('#list .choice').first().waitFor()
 await check()
 assert.equal(await page.locator('.choice').count(),clips.length)
 assert.equal(await page.locator('#chapters button').count(),clips[0].chapters.length)
 await page.evaluate(()=>document.fonts.ready)
 await shot('poster')
 assert.deepEqual(media,[])
 await click('#chapters button:nth-child(4)')
 assert.equal(new URL(await page.locator('#live').getAttribute('href')).searchParams.get('t'),cue.toFixed(2))
 await page.waitForFunction(()=>document.querySelector('#poster').src.endsWith('-03.webp')&&document.querySelector('#poster').naturalWidth===1120)
 assert.deepEqual(media,[])
 if(full){
   const test=async(movie,k)=>{
     const select='[data-mode='+k+']'
     if(await page.isDisabled(select)){
       assert.ok(!process.env.ALL_CODECS,'Required '+k+' decoding support is absent')
       return
     }
     const play=await page.isVisible('#cover')
     if(await page.getAttribute(select,'aria-pressed')!=='true')await click(select)
     if(play)await click('#cover')
     await page.waitForFunction(([file,w])=>{
       const v=document.querySelector('#video')
       return v.currentSrc.endsWith(file)&&v.videoWidth===w&&v.readyState>=2&&!v.seeking
     },[movie.id+'.'+k,k==='webm'?960:1920])
     const stats=await page.evaluate(()=>{
       const v=document.querySelector('#video')
       v.pause()
       return {time:v.currentTime,seconds:v.duration,muted:v.muted,width:v.videoWidth,height:v.videoHeight}
     })
     assert.ok(Math.abs(stats.seconds-movie.length)<.08)
     assert.ok(!stats.muted)
     assert.ok(stats.time+.12>=movie.chapters[3][0],JSON.stringify(stats))
     assert.ok(media.includes(movie.id+'.'+k))
     assert.ok(media.every(f=>f.startsWith(movie.id+'.')))
     const entry=new URL(await page.getAttribute('#live','href'))
     assert.equal(entry.pathname,new URL('detail/',url).pathname)
     assert.equal(entry.hash,movie.id==='flight'?'#flight':'#ride')
     assert.equal(entry.searchParams.get('line'),movie.id==='lake'?'lake':null)
     assert.ok(Math.abs(+entry.searchParams.get('t')-stats.time)<.5)
     const shared=await page.getAttribute('#download','href')
     assert.ok(shared.endsWith('/JXUST-'+movie.id[0].toUpperCase()+movie.id.slice(1)+'-4K.mp4'))
     logs.push({width,movie:movie.id,format:k,...stats})
     console.log('PASS',width,movie.id,k,stats.seconds,stats.time)
     await shot(movie.id+'-'+k)
   }
   const order=phone?['webm','mp4']:['mp4','webm']
   for(const [i,movie] of clips.entries()){
     if(i){
       await click('#list button:nth-child('+(i+1)+')')
       media.length=0
       await click('#chapters button:nth-child(4)')
       await check()
       assert.deepEqual(media,[])
     }
     for(const k of order)await test(movie,k)
     assert.ok(media.length)
   }
   await click('#share')
   await page.waitForFunction(()=>location.hash.includes('/')&&!document.querySelector('#message').hidden)
   assert.match(page.url(),new RegExp('#'+clips.at(-1).id+'/'))
 }
 assert.deepEqual(errors,[])
 console.log('Layout OK',width,height,'video requests after play',media.length)
 await context.close()
}
try{
 await view(1440,900,true)
 await view(390,844,true)
 await view(320,655,false)
 await view(844,390,false)
 await writeFile(out+'/cinema.json',JSON.stringify(logs,null,2))
}finally{await browser.close()}
