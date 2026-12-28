// Reader for the optional East Garden V08 meshes. The large arrays are never
// loaded by the standard tour. Axes, units and camera quaternions were converted
// at export time. The delta streams reset for every coordinate and mesh.
import * as T from 'three'
import {gunzipSync} from 'fflate'

export async function inflate(input){
 if(input[0]!==31)return input
 if(typeof DecompressionStream!=='function')return gunzipSync(input)
 const total=new DataView(input.buffer,input.byteOffset+input.byteLength-4,4).getUint32(0,true)
 if(total>190000000)throw Error('网格包尺寸异常')
 const stream=new Blob([input]).stream().pipeThrough(new DecompressionStream('gzip'))
 const out=new Uint8Array(total),reader=stream.getReader()
 let off=0
 for(;;){
   const {done,value}=await reader.read()
   if(done)break
   out.set(value,off);off+=value.byteLength
 }
 if(off!==total)throw Error('网格包不完整')
 return out
}
export async function atelier(input,progress=()=>{}){
 const bytes=await inflate(input)
 const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength)
 if(v.getUint32(0)!==0x4a584131)throw Error('场景版本不匹配')
 let cursor=8+v.getUint32(4,true)
 const meta=JSON.parse(new TextDecoder().decode(bytes.subarray(8,cursor)))
 const colors=meta.palette.map(([label,kind,rgb])=>[
    ...rgb.map(x=>Math.max(0,Math.min(255,Math.round(255*x)))),kind
 ])
 const scene=new T.Group()
 scene.name='三江东园 · V08'
 function decode(output,n,stride,start,scale){
    let last=0,a=cursor,b=a+n,c=b+n,d=c+n
    for(let j=0;j<n;j++){
       const u=bytes[a+j]|(bytes[b+j]<<8)|(bytes[c+j]<<16)|(bytes[d+j]<<24)
       last+=(u>>>1)^-(u&1)
       output[start+stride*j]=last*scale
    }
    cursor+=4*n
 }
 const basic=new T.MeshBasicMaterial({name:'architecture'})
 const wet=new T.MeshBasicMaterial({name:'water'})
 const batches=[]
 const lamps=[]
 let j=0
 for(const [name,role,n,num,placements,middle,far] of meta.meshes){
    const g=new T.BufferGeometry()
    const pos=new Float32Array(n*3)
    for(let axis=0;axis<3;axis++)decode(pos,n,3,axis,.001)
    const rgb=new Uint8Array(n*3),kind=new Uint8Array(n)
    const letters=name.startsWith('圖書館')
    for(let i=0;i<n;i++){
       const p=colors[bytes[cursor++]]
       rgb[i*3]=p[0];rgb[i*3+1]=p[1];rgb[i*3+2]=p[2]
       kind[i]=letters?17:p[3]
    }
    const ids=n<65536?new Uint16Array(num*3):new Uint32Array(num*3)
    decode(ids,num*3,1,0,1)
    g.setAttribute('position',new T.BufferAttribute(pos,3))
    g.setAttribute('color',new T.BufferAttribute(rgb,3,true))
    g.setAttribute('aKind',new T.BufferAttribute(kind,1))
    g.setIndex(new T.BufferAttribute(ids,1))
    g.computeBoundingBox();g.computeBoundingSphere()
    const instances=[]
    for(let i=0;i<placements;i++){
       const m=new T.Matrix4()
       for(let row=0;row<3;row++){
         for(let col=0;col<4;col++,cursor+=4)m.elements[4*col+row]=v.getFloat32(cursor,true)
       }
       instances.push(m)
    }
    const grass=name.startsWith('草地 | 自然杂草')
    const slope=role==='skyline'&&name.includes('山')
    const isCity=role==='city'||name.startsWith('校外 | 住宅')
    const isWater=role==='water'&&name.includes('园林水系')
    const writing=letters||/入口横字|题刻|立体馆名|校训|路名牌|旗帜|印纹 |球门、挂网/.test(name)
    const smallProps=/分段路沿|线性排水|沥青补缝|三角支撑|分层阅览室|三脚撑/.test(name)
    const flags={isWater,slope,isCity,writing,grass,role,smallProps}
    const mat=isWater?wet:basic
    // Make a separate draw range for each dormitory. All copies share vertex
    // buffers. For the thousands of grass tufts use a streamed instance buffer.
    function register(obj,rows=null){
      obj.name=name
      obj.matrixAutoUpdate=false
      const bounds=g.boundingBox.clone().applyMatrix4(obj.matrix)
      obj.userData.atelier=flags
      if(isWater)obj.userData.elevation=.17
      if(rows){
        obj.frustumCulled=false
        obj.instanceMatrix.setUsage(T.DynamicDrawUsage)
      }
      scene.add(obj)
      const radii=writing?[315,485]:grass?[22,38]:smallProps?[39,83]:isCity?[42,94]:role==='near'?[76,157]:
       role==='street'?[114,252]:slope?[330,660]:[163,337]
      const stages=[num,middle,far]
      if(writing||name.includes("白色石材嵌带"))stages[1]=num
      if(/旗帜|印纹 /.test(name))stages[2]=num
      if(role==='water')stages[1]=stages[2]=num
      if(slope)stages[1]=stages[2]=num
      batches.push({obj,rows,bounds,radii,stages,...flags})
    }
    if(!placements)register(new T.Mesh(g,mat))
    else if(placements<=7){
      for(const pose of instances){
        const shape=new T.BufferGeometry()
        shape.index=g.index;shape.attributes=g.attributes
        shape.boundingSphere=g.boundingSphere;shape.boundingBox=g.boundingBox
        const mesh=new T.Mesh(shape,mat)
        mesh.matrix.copy(pose)
        register(mesh)
      }
    }else {
      const mesh=new T.InstancedMesh(g,mat,placements)
      const rows=instances.map(p=>({p,box:g.boundingBox.clone().applyMatrix4(p)}))
      const bounds=new T.Box3()
      for(const {box} of rows)bounds.union(box)
      register(mesh,rows);batches[batches.length-1].bounds=bounds
    }
    if(/灯头|庭院照明|宫灯|路灯|广场.*灯/.test(name)){
       const bulb=new T.Vector3()
       for(let i=0;i<n;i++)if(kind[i]===9){
          bulb.fromArray(pos,i*3)
          if(!placements)lamps.push(bulb.clone())
          else for(const m of instances)lamps.push(bulb.clone().applyMatrix4(m))
       }
    }
    if(++j%90===0)progress(53+7*j/meta.meshes.length,'正在拼装建筑与水岸')
 }
 if(cursor!==bytes.length)throw Error('模型索引与网格不一致')
 const bins=new Map()
 for(const v of lamps){
    const k=[v.x,v.y,v.z].map(x=>Math.round(x/2)).join('/')
    if(!bins.has(k))bins.set(k,{pos:new T.Vector3(),n:0})
    const o=bins.get(k);o.pos.add(v);o.n++
 }
 const lights=[...bins.values()].filter(o=>o.n>=3).map(o=>o.pos.multiplyScalar(1/o.n).toArray())
 const view=new T.Frustum(),proj=new T.Matrix4(),near=new T.Vector3()
 const reflected=new T.Box3()
 function inFrame(box,panorama,distance){
    if(panorama||distance<14||view.intersectsBox(box))return true
    // At a low angle the mirror may show an upper storey above the view.
    reflected.copy(box)
    reflected.min.y=.34-box.max.y
    reflected.max.y=.34-box.min.y
    return view.intersectsBox(reflected)
 }
 function select(camera,quality,panorama=false){
   camera.updateMatrixWorld()
   view.setFromProjectionMatrix(proj.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse))
   const p=camera.position
   const factor=quality===2?1:quality===1?.77:.56
   // A12 is a survey from 1530 m up. Using a ground-level clip radius
   // there used to hide all streetside apartment blocks in a single frame.
   const cityRange=Math.max(1430,Math.min(3550,2.3*p.y))
   for(const {obj,rows,bounds,radii,stages,isCity,slope,grass,isWater,role,smallProps} of batches){
     if(isWater)continue
     const limit=grass?radii[0]*factor:smallProps?81*factor:isCity?cityRange:role==='near'?238*factor:role==='street'?555*factor:Infinity
     let distance=bounds.clampPoint(p,near).distanceTo(p)
     if(distance>limit||!inFrame(bounds,panorama,distance)){obj.visible=false;continue}
     if(rows){
        // The union can surround the whole campus. Pick detail from actual
        // visible placements instead of the enclosing box, even in flight.
        let n=0
        distance=Infinity
        for(const {p:m,box} of rows){
           const dist=box.clampPoint(p,near).distanceTo(p)
           if(dist>limit||!inFrame(box,panorama,dist))continue
           if(dist<distance)distance=dist
           obj.setMatrixAt(n++,m)
        }
        obj.count=n
        if(n===0){obj.visible=false;continue}
        obj.instanceMatrix.clearUpdateRanges()
        obj.instanceMatrix.addUpdateRange(0,n*16)
        obj.instanceMatrix.needsUpdate=true
     }
     const band=distance<radii[0]*factor?0:distance<radii[1]*factor?1:2
     if(!stages[band]){obj.visible=false;continue}
     obj.visible=true
     obj.geometry.setDrawRange(0,stages[band]*3)
     obj.castShadow=!slope&&!isCity&&!grass&&distance<153&&quality>0
   }
 }
 return {scene,meta,select,lights,batches}
}

export function vantagePoints(meta){
 return meta.cameras.map(([id,title,p,rotation,fov])=>{
    const q=new T.Quaternion().fromArray(rotation).normalize()
    const target=new T.Vector3(0,0,-50).applyQuaternion(q).add(new T.Vector3(...p)).toArray()
    const roll=new T.Euler().setFromQuaternion(q,'YXZ').z
    const weather=({A01:'afterglow',A04:'rain',A07:'golden',A14:'golden',A16:'dusk',B07:'dusk',C07:'dusk',C08:'dusk',D01:'golden',D04:'golden',E08:'dusk',E13:'golden'})[id]||'day'
    return {id,name:title,v08:true,description:'原模型机位 · '+id,p,target,fov,roll,frameAspect:16/9,at:[p[0],p[2]],kind:'air',weather}
 })
}

export function originalFlight({trajectory:frames,shots,fps}){
 // Interpolate within a continuous shot only. Shot boundaries are hard cuts.
 const count=frames.length
 const plot=[]
 for(const [,,,start,length] of shots){
    for(let i=start;i<start+length;i+=5)plot.push([frames[i][0],-frames[i][1],i===start])
 }
 const rad=Math.PI/180
 function position(t){
    const phase=Math.max(0,Math.min(t*count,count-1))
    const [title,lens,season,start,n]=shots.find(s=>phase>=s[3]&&phase<s[3]+s[4])
    const i=Math.floor(phase),a=frames[i],b=frames[Math.min(i+1,start+n-1)]
    const [x,y,h,yaw,pitch,roll]=a.map((v,j)=>v+(phase-i)*(j<3?b[j]-v:((b[j]-v+540)%360)-180))
    const dir=new T.Vector3(Math.sin(yaw*rad)*Math.cos(pitch*rad),Math.sin(pitch*rad),-Math.cos(yaw*rad)*Math.cos(pitch*rad))
    const up=new T.Vector3(0,1,0).applyAxisAngle(dir,-roll*rad)
    return {position:new T.Vector3(x,h,-y),focus:dir,up,fov:2*Math.atan(36*.5625/(2*lens))/rad,title,season}
 }
 return {seconds:count/fps,position,plot}
}
