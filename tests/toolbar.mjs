// Responsive header at breakpoints. Layout-only pass, then run the browser
// suites for interaction on the actual Three.js scene.
import {launch,url} from './browser-util.mjs'
import assert from 'node:assert/strict'
const browser=await launch()
let total=0
try{
 for(const touch of [true,false]){
   const context=await browser.newContext({hasTouch:touch,isMobile:touch})
   const page=await context.newPage()
   await page.route('**/*-campus.js',r=>r.fulfill({status:200,contentType:'application/javascript',body:''}))
   await page.goto(url+'detail/',{waitUntil:'domcontentloaded'})
   await page.evaluate(async()=>{document.getElementById('load').hidden=true;await document.fonts.ready})
   for(const width of [320,350,367,368,375,390,414,419,420,500,568,620,621,640,721,768,820,821,844,927,940,941,960,1024,1280,1440]){
     const height=width>=500&&width<940?390:844
     await page.setViewportSize({width,height})
     const issues=await page.evaluate(()=>{
       const sel=['home','cinema','showcase','weather','edition','guide','mini']
       const boxes=sel.map(id=>[id,document.getElementById(id).getBoundingClientRect()])
       const bad=[]
       for(const [i,[id,a]] of boxes.entries()){
         if(a.left<-.1||a.right>innerWidth+.1||a.top<0||a.bottom>innerHeight||a.width<10||a.height<10)
            bad.push([id,'bounds',a.left,a.right,a.width,a.height])
         if(id==='cinema'||id==='showcase'){
            const top=document.elementFromPoint(a.x+a.width/2,a.y+a.height/2)
            if(!document.getElementById(id).contains(top))bad.push([id,'covered',top?.id,top?.tagName])
         }
         for(const [other,b] of boxes.slice(i+1)){
           if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>.5&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>.5)
              bad.push([id,other,'overlap'])
         }
       }
       return bad
     })
     assert.deepEqual(issues,[],width+' × '+height+' touch '+touch+' '+JSON.stringify(issues))
     total++
   }
   await context.close()
 }
 console.log('PASS',total,'header layouts, no overlap')
}finally{await browser.close()}
