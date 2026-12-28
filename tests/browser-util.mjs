import {chromium} from 'playwright-core'
import {existsSync} from 'node:fs'
import {resolve} from 'node:path'
export const url=process.env.TOUR_URL||'http://127.0.0.1:4180/jxust-sanjiang-east-3d/'
export const out=resolve(process.env.OUT||'.tmp')
export async function launch(){
  const executablePath=process.env.CHROME||['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/usr/bin/google-chrome','/usr/bin/chromium','C:/Program Files/Google/Chrome/Application/chrome.exe'].find(existsSync)
  return await chromium.launch({executablePath,headless:true,args:['--enable-webgl','--enable-gpu','--ignore-gpu-blocklist','--disable-background-timer-throttling','--disable-renderer-backgrounding','--disable-backgrounding-occluded-windows',...(process.env.SOFTWARE?['--use-angle=swiftshader','--enable-unsafe-swiftshader']:[])]})
}
export async function load(browser,width=1440,height=900,touch=false,source=url+'?qa=1',offline=false){
 const context=await browser.newContext({viewport:{width,height},deviceScaleFactor:1,isMobile:touch,hasTouch:touch,acceptDownloads:true,offline})
 const page=await context.newPage()
 const waitForLoad=process.env.SOFTWARE?180000:80000
 if(process.env.SOFTWARE)page.setDefaultTimeout(120000)
 const errors=[]
 page.on('pageerror',e=>{errors.push(e.message);console.log('PAGE ERROR',e.message.slice(0,500))})
 page.on('console',m=>{if(m.type()==='error'){errors.push(m.text());if(errors.length<5)console.log('ERROR',m.location().url,m.text().slice(0,1400))}else if(m.type()==='warning')console.log('warn',m.text().slice(0,300))})
 const start=Date.now()
 await page.goto(source,{waitUntil:'domcontentloaded',timeout:waitForLoad})
 await page.waitForFunction(()=>window.tour||!document.getElementById('retry').hidden,null,{timeout:waitForLoad})
 if(!await page.evaluate(()=>!!window.tour))throw Error(await page.locator('#status').innerText())
 const loadTime=Date.now()-start
 await page.waitForSelector('#load',{state:'hidden'})
 const gl=await page.evaluate(()=>{const g=document.getElementById('world').getContext('webgl2');const e=g.getExtension('WEBGL_debug_renderer_info');return e?g.getParameter(e.UNMASKED_RENDERER_WEBGL):'WebGL2'})
 console.log('loaded',width,height,loadTime,gl)
 return {context,page,errors,loadTime,gl}
}
