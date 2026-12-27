// Bake ground contact, broad directional shadows and lamp pools in metres.
// Only the V08 edition uses this map. The Blender reconstruction has its own bake.
import {atelier} from '../src/atelier.js'
import {gunzipSync} from 'node:zlib'
import {readFile} from 'node:fs/promises'
import {spawnSync} from 'node:child_process'
const {meta,lights}=await atelier(await readFile('assets/atelier.bin'))
const b=gunzipSync(await readFile('assets/survey.bin'))
const [,scale,W,H,ox,oz,n]=new Uint32Array(b.buffer,b.byteOffset,8)
const heights=new Uint8Array(b.buffer,b.byteOffset+32+n*8+3*W*H,W*H)
const R=new Uint8Array(W*H),G=R.slice(),B=R.slice()
const clamp=(x,l=0,h=1)=>Math.min(h,Math.max(l,x))
const sun=[.64/1.02,-.619/1.02]
function dab(layer,x,z,r,weight,az=1){
   if(x<-ox||x>W/scale-ox||z<-oz||z>H/scale-oz)return
   const X=(x+ox)*scale,Z=(z+oz)*scale,w=r*scale,d=w*az
   for(let j=Math.max(0,Math.floor(Z-d));j<Math.min(Z+d,H);j++)
    for(let i=Math.max(0,Math.floor(X-w));i<Math.min(X+w,W);i++){
      const k=j*W+i
      const s=1-((i-X)/w)**2-((j-Z)/d)**2
      if(s<=0)continue
      const v=weight*s*s
      layer[k]=clamp(layer[k]+v*(1-layer[k]/255),0,255)
    }
}
let rnd=7389
const noise=()=>((rnd=(Math.imul(rnd,1103515245)+12345)>>>0)/4294967296)
// A short distance transform softens building footprints. A separate
// height ray projects the direction of the midsummer sun.
for(let z=1;z<H-1;z++)for(let x=1;x<W-1;x++){
 const q=z*W+x,h=heights[q]
 if(h<2)continue
 if(h>=4){R[q]=134}
 else R[q]=58
 if(h<4||heights[q+1]<h-1||heights[q-W]<h-1||heights[q-1]<h-1||heights[q+W]<h-1||q%7===2){
    for(let k=0;k<h*scale;k++){
      const v=q+Math.round(k*sun[0])+Math.round(k*sun[1])*W
      if(v>=0&&v<G.length)G[v]=Math.max(G[v],h<4?151:207)
    }
 }
}
function blur(a,r,passes=1){
 let buf=new Uint8Array(a.length)
 function pass(src,dst,width,height,stride,row){
    for(let j=0;j<height;j++){
       let k=j*row,sum=0
       for(let i=-r;i<width;i++){
          if(i+r<width)sum+=src[k+(i+r)*stride]
          if(i<0)continue
          dst[k+i*stride]=Math.round(sum/(2*r+1))
          if(i-r>=0)sum-=src[k+(i-r)*stride]
       }
    }
 }
 for(let j=0;j<passes;j++){
   pass(a,buf,W,H,1,W)
   pass(buf,a,H,W,W,1)
 }
}
const broad=R.slice()
blur(broad,7,3);blur(R,2,1)
for(let j=0;j<R.length;j++)R[j]=Math.min(220,R[j]*.83+broad[j]*.73)
for(const [x,z,h,kind,seed,span] of meta.trees){
   const r=Math.min(h*.48,span*.48)
   dab(R,x,z,Math.max(1.,r*.57),168)
   dab(R,x,z,r*1.55,104)
   const y=h*(kind===2?.85:.66)
   const cx=x+sun[0]*y,cz=z+sun[1]*y
   dab(G,cx,cz,r*.97,99)
   for(let j=0;j<11;j++){
      const a=noise()*6.283185,d=Math.sqrt(noise())*r*.88
      dab(G,cx+Math.cos(a)*d,cz+Math.sin(a)*d,r*(.22+noise()*.52),107+93*noise())
   }
}
for(const [x,z,h,w,k] of meta.cover){
   if(k===3)continue
   dab(R,x,z,Math.max(.7,w*.72),155)
   dab(G,x+h*sun[0],z+h*sun[1],Math.max(.55,w*.77),157)
}
for(const [x,y,z] of lights){
   const r=clamp(y*1.19,2.4,12.)
   dab(B,x,z,r+3,83);dab(B,x,z,r,210)
}
blur(G,1,1);blur(B,1,1)
const rgb=Buffer.alloc(3*W*H)
for(let i=0;i<R.length;i++){
    rgb[3*i]=R[i];rgb[3*i+1]=G[i];rgb[3*i+2]=B[i]
}
const p=spawnSync(process.env.FFMPEG||'ffmpeg',['-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',W+'x'+H,'-i','pipe:0','-vf','scale=2304:2150:flags=lanczos','-c:v','libwebp','-quality','87','-compression_level','5','-frames:v','1','assets/shade.webp'],{input:rgb})
if(p.status!==0)throw p.error||Error(p.stderr)
console.log('V08 contact map',W,H,lights.length)
