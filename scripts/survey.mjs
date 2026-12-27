// Derive walking surfaces and a compressed column of flight-collision voxels
// for every 50 cm cell in the detailed scene. Rebuild with npm run survey.
// Coordinates follow the website (+X east, -Z toward the top of the campus).
import {atelier} from '../src/atelier.js'
import {readFile,writeFile} from 'node:fs/promises'
import {gzipSync} from 'node:zlib'
import * as T from 'three'
const {meta,batches,lights}=await atelier(await readFile('assets/atelier.bin'))
const res=2,W=2880,H=2688,ox=852,oz=834,N=W*H
const terrain=new Uint8Array(N),lake=new Uint8Array(N)
const lo=new Uint32Array(N),hi=new Uint32Array(N),barrier=new Uint8Array(N)
const tall=new Uint8Array(N)
function block(i,y0,y1){
 const bottom=Math.max(0,Math.min(63,Math.floor(y0)))
 const top=Math.max(bottom,Math.min(63,Math.floor(y1)))
 if(bottom<32)lo[i]|=(-1<<bottom)&(-1>>>Math.max(0,31-top))
 if(top>=32)hi[i]|=(-1<<Math.max(bottom-32,0))&(-1>>>(63-top))
}
function line(x,z,y,a,b,h){
 const n=Math.ceil(Math.max(Math.abs(a-x),Math.abs(b-z))*1.23)
 for(let j=0;j<=n;j++){
    const u=n?j/n:0
    const X=Math.round(x+(a-x)*u),Z=Math.round(z+(b-z)*u)
    if(X<0||Z<0||X>=W||Z>=H)continue
    const i=Z*W+X
    block(i,y,h)
    if(y<6.1&&h>0)barrier[i]=Math.max(barrier[i],Math.min(252,Math.floor(h*40)))
    tall[i]=Math.max(tall[i],Math.ceil(h))
 }
}
const p0=new T.Vector3(),p1=new T.Vector3(),p2=new T.Vector3()
function sample(obj,transform){
 const {position,aKind}=obj.geometry.attributes
 const f=obj.geometry.index.array
 const library=obj.name.startsWith('图书馆 | 主体')
 const walkway=/临水步道|石拱桥|花岗石栏杆与桥面|桥面|文化长廊|西岸木|文化栈道/.test(obj.name)
 const excluded=/地标原石|双弧|女神|喷泉|雕塑|印纹|篆印|景石|草地 \||校外地表|设备风口|座椅/.test(obj.name)
 const soil=/湖岸|护坡/.test(obj.name)
 const bridge=/石拱桥/.test(obj.name)
 for(let j=0;j<f.length;j+=3){
    const a=f[j],b=f[j+1],c=f[j+2],k=aKind.array[a]
    const A=p0.fromBufferAttribute(position,a).applyMatrix4(transform)
    const B=p1.fromBufferAttribute(position,b).applyMatrix4(transform)
    const C=p2.fromBufferAttribute(position,c).applyMatrix4(transform)
    const min=Math.min(A.y,B.y,C.y),max=Math.max(A.y,B.y,C.y)
    if(max<.03||min>85)continue
    const x=(A.x+ox)*res,z=(A.z+oz)*res
    const u=(B.x-A.x)*res,v=(B.z-A.z)*res
    const s=(C.x-A.x)*res,t=(C.z-A.z)*res
    const left=Math.max(0,Math.ceil(x+Math.min(0,u,s)-1e-5)),right=Math.min(W-1,Math.floor(x+Math.max(0,u,s)+1e-5))
    const top=Math.max(0,Math.ceil(z+Math.min(0,v,t)-1e-5)),bottom=Math.min(H-1,Math.floor(z+Math.max(0,v,t)+1e-5))
    const area=u*t-v*s,dy=B.y-A.y,dh=C.y-A.y
    const wall=Math.abs(area)<.02||area*area<2.2*((v*dh-dy*t)**2+(s*dy-u*dh)**2)
    const water=k===11
    const paving=(k===1||k===5||k===10||k===6||k===4||k===19||k===0||k===14)
    const walk=!water&&!excluded&&!wall&&paving&&(max<.82||((library||walkway||soil||k===1||k===5)&&max<5.21))
    if(!water&&!walk&&max>.58&&max-min>.22&&min<60){
       if(!((bridge||library)&&max<=5.1&&(k===1||k===5||k===0)&&max-min<.64)){
         line(x,z,min,x+u,z+v,max)
         line(x+u,z+v,min,x+s,z+t,max)
         line(x+s,z+t,min,x,z,max)
       }
    }
    if(Math.abs(area)<.00001)continue
    for(let Z=top;Z<=bottom;Z++)for(let X=left;X<=right;X++){
       const d=((X-x)*t-(Z-z)*s)/area,e=((Z-z)*u-(X-x)*v)/area
       if(d<-.00002||e<-.00002||d+e>1.00002)continue
       const i=Z*W+X,y=A.y+d*dy+e*dh
       if(water){lake[i]=1;continue}
       if(walk){
          if(y<5.93)terrain[i]=Math.max(terrain[i],Math.round(y*40))
       }else if(min<5.9&&y>.63&&max<6.24){
          barrier[i]=Math.max(barrier[i],Math.round(y*40))
       }
       if(y>.83)block(i,y,y)
       tall[i]=Math.max(tall[i],Math.ceil(y))
    }
 }
}
for(const {obj,rows,isCity,slope,grass} of batches){
 if(isCity||slope||grass||obj.name.startsWith('周边道路'))continue
 if(rows)for(const item of rows)sample(obj,item.p)
 else sample(obj,obj.matrix)
}
for(const [x,z,h,k,seed,w,base] of meta.trees){
 const X=Math.round((x+ox)*res),Z=Math.round((z+oz)*res)
 if(X<0||Z<0||X>=W||Z>=H)continue
 const i=Z*W+X
 block(i,base,base+h*.83)
 barrier[i]=Math.max(110,barrier[i])
 tall[i]=Math.max(tall[i],Math.ceil(base+h))
}
let wet=0,wall=0,land=0
for(let i=0;i<N;i++){
   if(lake[i]&&terrain[i]<8){terrain[i]=254;wet++;continue}
   if(barrier[i]>terrain[i]+16){terrain[i]=253;wall++;continue}
   // Preserve the approaches to the south and east gates.
   if(!terrain[i]){
      const x=i%W/res-ox,z=Math.floor(i/W)/res-oz
      if((z>=390&&z<=481&&x>-470&&x<530)||(x>517&&x<=570&&z<420&&z>-393))terrain[i]=4
   }
   if(terrain[i])land++
}
const palette=new Map(),mask=[]
const lut=new Uint16Array(N)
for(let i=0;i<N;i++){
 const id=lo[i]+':'+hi[i]
 let n=palette.get(id)
 if(n===undefined){n=palette.size;palette.set(id,n);mask.push(lo[i],hi[i])}
 lut[i]=n
}
if(palette.size>=65536)throw Error('column dictionary limit')
const header=new Int32Array([0x31534a58,res,W,H,ox,oz,palette.size,0])
const bytes=a=>Buffer.from(a.buffer,a.byteOffset,a.byteLength)
const content=Buffer.concat([bytes(header),bytes(new Uint32Array(mask)),bytes(terrain),bytes(lut),bytes(tall)])
const compressed=gzipSync(content,{level:7})
await writeFile('assets/survey.bin',compressed)
console.log({land,wet,wall,columns:palette.size,bytes:compressed.length,lights:lights.length})
