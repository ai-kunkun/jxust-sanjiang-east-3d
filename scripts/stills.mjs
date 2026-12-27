// Capture native WebGL views and equirectangular JPEGs. Run against npm start.
import {launch,load,url,out} from '../tests/browser-util.mjs'
import {mkdir,writeFile} from 'node:fs/promises'
import {resolve} from 'node:path'
import assert from 'node:assert/strict'

const ids=(process.env.CAMERAS||'A01 A03 A05 A08 A12 B04 B07 C03 C04 C05 C07 C08 C10 C15 C16 D01 D03 E02 E08 E10 E14 gate').split(' ').filter(Boolean)
const spheres=new Set((process.env.PANORAMAS??'A01 A05 A08 B04 C05 C07 D01 E08 E14').split(' '))
const browser=await launch()
try{
  for(const detail of [true,false]){
    const dir=resolve(out,detail?'detail':'light')
    await mkdir(dir,{recursive:true})
    await mkdir(resolve(out,'360'),{recursive:true})
    const {page,context,errors}=await load(browser,1696,954,false,url+(detail?'detail/':'')+'?qa=1&quality=high&clean=1')
    await page.evaluate(()=>{tour.pause(true);tour.clean(true)})
    async function resize(width,height){
      await page.setViewportSize({width,height})
      // The compositor can deliver the resize event after the DevTools
      // response. Do not capture the previous viewport's backing buffer.
      await page.waitForFunction(([w,h])=>{
        const c=document.getElementById('world')
        return innerWidth===w&&innerHeight===h&&Math.abs(c.width/c.height-w/h)<.003
      },[width,height])
      await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r()))))
    }
    async function snapshot(id){
      assert.match(id,/^[a-zA-Z0-9_-]+$/)
      const frame=await page.evaluate(key=>{
         tour.go(key)
         if(tour.get().id!==key)throw Error(key)
         const frame=tour.snapshot('image/jpeg',.959)
         const canvas=document.getElementById('world')
         if(Math.abs(canvas.width/canvas.height-innerWidth/innerHeight)>.003)throw Error('Stale size for '+key)
         return frame
      },id)
      const save=async(path,data)=>{
        assert.ok(data.startsWith('data:image/jpeg;base64,')&&data.length>24000)
        await writeFile(path,Buffer.from(data.substring(data.indexOf(',')+1),'base64'))
      }
      await save(resolve(dir,id+'.jpg'),frame)
      if(detail&&spheres.has(id)){
         await save(resolve(out,'360',id+'.jpg'),await page.evaluate(()=>tour.pano()))
      }
      console.log('Saved',detail?'V08':'Light',id)
    }
    if(detail)for(const id of ids)await snapshot(id)
    await resize(1460,642)
    await snapshot('sunset')
    await resize(1704,1278)
    for(const id of ['plaza','lawn'])await snapshot(id)
    assert.deepEqual(errors,[])
    await context.close()
  }
}finally{
  await browser.close()
}
