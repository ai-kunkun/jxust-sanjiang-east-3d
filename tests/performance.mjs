// Local observations only. Touch emulation uses the desktop GPU.
import {launch,load,url,out as dir} from './browser-util.mjs'
import {writeFile,mkdir} from 'node:fs/promises'
const results=[]
await mkdir(dir,{recursive:true})
const browser=await launch()
try {
for(const [width,height,mobile] of [[1440,810,false],[390,844,true]]){
 const {context,page,errors}=await load(browser,width,height,mobile,url+'detail/?qa=1&clean=1')
 await page.bringToFront()
 async function measure(id,seconds=3){
    const data=await page.evaluate(async ([id,seconds])=>{
      if(id==='flight'||id==='ride')tour.mode(id)
      else if(id!=='A01')tour.go(id)
      const sleep=ms=>new Promise(r=>setTimeout(r,ms))
      await sleep(420)
      let t0=performance.now(),t=t0,p=tour.get().perf
      while(t-t0<seconds*1000)t=await new Promise(requestAnimationFrame)
      let q=tour.get().perf
      return {id,hz:+((q.frames-p.frames)*1000/(t-t0)).toFixed(2),tier:q.tier,n:q.triangles,calls:q.draws,mp:q.pixels}
    },[id,seconds])
    results.push({width,height,mobile,...data})
    console.log(width,JSON.stringify(data))
    await page.screenshot({path:dir+'/'+width+'-'+id+'.jpg',quality:88})
 }
 for(const id of ['A01','plaza','C07','flight','ride'])await measure(id,id==='A01'?6:2.2)
 if(errors.length)throw Error(errors[0])
 await context.close()
}
await writeFile(dir+'/performance.json',JSON.stringify(results,null,2)+'\n')
}finally{await browser.close()}
