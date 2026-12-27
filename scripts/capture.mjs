// Offline-quality rendering of the real WebGL camera. No screen recording, so
// GPU stalls do not skip frames. Set TOUR_URL to a local 'npm start' instance.
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {mkdir,writeFile,rename} from 'node:fs/promises'
import {resolve} from 'node:path'
import {launch,load,url,out} from '../tests/browser-util.mjs'
import assert from 'node:assert/strict'

const mode=process.argv[2]||'flight'
if(!['flight','ride','lake'].includes(mode))throw Error('Choose flight, ride, or lake')
const edition=process.env.LIGHT?'':'detail/'
const w=+(process.env.W||1920),h=+(process.env.H||1080),fps=+(process.env.FPS||30)
const duration={flight:60,ride:120,lake:55}[mode]
const n=duration*fps
const prefix=resolve(out,(edition?'V08':'Light')+'-'+mode)
await mkdir(out,{recursive:true})
const src=url+edition+'?qa=1&quality=high&clean=1'+(mode==='lake'?'&line=lake':'')
const browser=await launch()
const track={mode,fps,duration,width:w,height:h,format:'Three.js X,Y,Z, qX,qY,qZ,qW, vertical FOV (degrees)',frames:[]}
const temp=prefix+'.partial.mp4'
const start=Date.now()
let proc
try{
 const {page,errors}=await load(browser,w,h,false,src)
 const sizes=await page.evaluate(m=>{
   tour.pause(true);tour.mode(m);tour.clean(true)
   return tour.get().perf.pixels
 },mode==='flight'?'flight':'ride')
 assert.deepEqual(sizes,[w,h])
 const music=process.env.MUSIC||'assets/four-seasons.mp3'
 const args=[
  '-hide_banner','-nostats','-loglevel','error','-y','-f','image2pipe','-framerate',String(fps),'-vcodec','mjpeg','-threads','2','-i','pipe:0','-i',music,
  '-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p',
  '-c:v','libx264','-threads','4','-preset','veryfast','-crf',String(process.env.CRF||18),'-pix_fmt','yuv420p','-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-g',String(fps*2),
  '-c:a','aac','-b:a','192k','-ar','48000','-af','afade=t=in:d=1,afade=t=out:st='+(duration-3)+':d=3',
  '-movflags','+faststart','-map_metadata','-1','-metadata','title=三江东园 · '+(mode==='flight'?'四季航拍':mode==='ride'?'四季过山车':'水岸线'),
  '-t',String(duration),temp]
 proc=spawn(process.env.FFMPEG||'ffmpeg',args,{stdio:['pipe','ignore','inherit']})
 const status=once(proc,'close')
 let failed=null
 proc.stdin.on('error',e=>failed=e)
 for(let i=0;i<n;i++){
   // The small positive bias prevents IEEE rounding to the previous shot.
   const {frame,pose}=await page.evaluate(t=>tour.captureFrame(t,.963),(i+.000001)/n)
   assert.ok(frame.startsWith('data:image/jpeg;base64,')&&frame.length>12000&&pose.every(Number.isFinite))
   if(failed)throw failed
   if(!proc.stdin.write(Buffer.from(frame.slice(frame.indexOf(',')+1),'base64')))await once(proc.stdin,'drain')
   track.frames.push(pose.map(v=>+v.toFixed(7)))
   if(i%(fps*5)===0)console.log('Frame',i,'/',n,((Date.now()-start)/1000).toFixed(1),'s')
 }
 proc.stdin.end()
 const [code]=await status
 assert.equal(code,0)
 assert.deepEqual(errors,[])
 await rename(temp,prefix+'.mp4')
 await writeFile(prefix+'.json',JSON.stringify(track))
 console.log('Saved',prefix,n,'frames in',((Date.now()-start)/1000).toFixed(1),'s')
}finally{
 if(proc&&proc.exitCode===null)proc.stdin.end()
 await browser.close()
}
