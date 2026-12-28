// Collision field derived from the same V08 mesh triangles as the visible scene.
// Terrain is stored in 2.5 cm steps. Occupied flight cells use 64 one-metre
// vertical slices per column. More than seven million columns share a dictionary.
import {inflate} from './atelier.js'
import profiles from '../data/rail-profiles.json' with {type:'json'}

// The compact sequence records the terrain envelope used to lay each
// filmed track. Walking, support bases and clearance tests always
// use the latest collision field.
function railProfile(cfg,steps){
 const profile=profiles.routes?.find(q=>q.steps===steps&&JSON.stringify(q.track)===JSON.stringify(cfg.track))
 if(!profile)return null
 const heights=new Uint8Array(steps)
 let next=0
 for(const [count,h] of profile.runs){
    if(!Number.isInteger(count)||count<1||!Number.isInteger(h)||h<0||h>255)throw Error('Invalid track sample')
    heights.fill(h,next,next+count)
    next+=count
 }
 if(next!==steps)throw Error('Incomplete track profile')
 return heights
}
function walkable(v){return v>0&&v<253}
const clamp=(v,min,max)=>Math.max(min,Math.min(max,v))
export async function survey(src){
 const input=typeof src!=='string'?src:new Uint8Array(await fetch(src).then(r=>{
   if(!r.ok)throw Error('通行数据下载失败 '+r.status)
   return r.arrayBuffer()
 }))
 const bytes=await inflate(input)
 const b=bytes.buffer,start=bytes.byteOffset
 const [key,res,W,H,ox,oz,count]=new Uint32Array(b,start,8)
 if(key!==0x31534a58||32+count*8+4*W*H!==bytes.length)throw Error('通行数据不完整')
 const N=W*H,offset=start+32+8*count
 const dict=new Uint32Array(b,start+32,2*count)
 const terrain=new Uint8Array(b,offset,N)
 const lut=new Uint16Array(b,offset+N,N)
 const tall=new Uint8Array(b,offset+N*3,N)
 const offsets=[1,W,-1,-W]
 const grid=(x,z)=>{
   const X=Math.round((x+ox)*res),Z=Math.round((z+oz)*res)
   return (X<1||Z<1||X>=W-1||Z>=H-1)?-1:Z*W+X
 }
 const water=(x,z)=>terrain[grid(x,z)]===254
 function height(x,z){
   const i=grid(x,z),h=terrain[i]
   if(!walkable(h))return null
   let avg=2*h,n=2
   for(const o of offsets){
      const q=terrain[i+o]
      if(!walkable(q))return null
      if(Math.abs(q-h)<16){avg+=q;n++}
   }
   return avg/(40*n)
 }
 function safe(x,z){
    let h=height(x,z)
    if(h!==null)return [x,h+1.65,z]
    const X=clamp(x,-ox+1,W/res-ox-1),Z=clamp(z,-oz+1,H/res-oz-1)
    for(let r=.5;r<260;r+=r<22?.5:r<70?1.25:3){
       const n=Math.min(200,Math.ceil(2*Math.PI*r*2))
       for(let i=0;i<n;i++){
          const a=i*2*Math.PI/n,u=X+r*Math.cos(a),v=Z+r*Math.sin(a)
          h=height(u,v)
          if(h!==null)return [u,h+1.65,v]
       }
    }
    return [0,1.65+(height(0,429)??.2),429]
 }
 function maxHeight(x,z,radius=2.9){
   const i=grid(x,z)
   if(i<0)return 0
   const n=Math.ceil(radius*res)
   let h=0
   for(let dz=-n;dz<=n;dz++)for(let dx=-n;dx<=n;dx++)h=Math.max(h,tall[i+W*dz+dx]||0)
   return h
 }
 const solid=(i,y)=>y>=0&&y<64&&((dict[2*lut[i]+(y>>5)]>>>(y&31))&1)
 function clear(i,y){
   if(i===-1)return true
   const g=terrain[i]
   if(g===254&&y<.59||walkable(g)&&y<g/40+.54&&!(g>98&&y<g/40-1.26&&y>.74))return false
   return !(solid(i,y-.28)||solid(i,y+.29))
 }
 function free(x,y,z){
    if(y<.51||y>1800||Math.abs(x)>1710||Math.abs(z)>1760)return false
    if(y>=65)return true
    const i=grid(x,z)
    if(i<0)return true
    return clear(i,y)&&clear(i-1,y)&&clear(i+1,y)&&clear(i+W,y)&&clear(i-W,y)
 }
 function move(p,dx,dy,dz,fly=false){
    let h=fly?null:height(p.x,p.z)
    const steps=Math.ceil(Math.hypot(dx,dy,dz)/.16)||1
    function tryStep(u,v,w){
       const x=p.x+u,y=p.y+v,z=p.z+w
       if(fly){
          if(!free(x,y,z)){
             // A supplied camera may sit inside the safety margin beside a
             // railing. A clear adjacent cell lets the user leave the shot.
             if(free(p.x,p.y,p.z))return false
             for(const [a,c] of [[1,0],[-1,0],[0,1],[0,-1]]){
                if(free(x+a*.57,y,z+c*.57)){p.x=x+a*.57;p.z=z+c*.57;p.y=y;return true}
             }
             return false
          }
          p.y=y
       }else{
          const g=height(x,z)
          const footOfStairs=Math.max(Math.abs(x),Math.abs(z))<75&&Math.min(Math.abs(x),Math.abs(z))<12
          if(g===null||h===null||Math.abs(g-h)>(footOfStairs?.79:.465))return false
          h=g
       }
       p.x=x;p.z=z
       return true
    }
    for(let j=0;j<steps;j++){
       if(!tryStep(dx/steps,dy/steps,dz/steps)){
          if(fly&&dy)tryStep(0,dy/steps,0)
          if(dx)tryStep(dx/steps,0,0)
          if(dz)tryStep(0,0,dz/steps)
       }
    }
    return fly?p.y:(h??.12)+1.65
 }
 return {height,safe,free,move,floor:height,water,maxHeight,railProfile}
}
