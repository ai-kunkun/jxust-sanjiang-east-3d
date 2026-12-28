// Derived from original V08 stems, leaf positions and paired Cycles views.
// Close trees keep geometric branches, folded fans and wind-animated sprays.
// Distant rows use two orthogonal silhouettes with their roots fixed in place.
import * as T from 'three'
import {inflate} from './atelier.js'
import {foliarMaterial} from './specimens.js'

export async function readNursery(urls){
 const [packed,atlas]=await Promise.all([
    fetch(urls['nursery.bin']).then(r=>{if(!r.ok)throw Error('无法读取近景树木');return r.arrayBuffer()}),
    new T.TextureLoader().loadAsync(urls['canopy.webp'])
 ])
 atlas.colorSpace=T.SRGBColorSpace
 atlas.anisotropy=2
 const data=await inflate(new Uint8Array(packed))
 const v=new DataView(data.buffer,data.byteOffset,data.byteLength)
 if(v.getUint32(0)!==0x4a585431)throw Error('树木包版本不匹配')
 const forms=[]
 let i=4
 function coords(n){
    const arr=new Float32Array(n*3)
    for(let axis=0;axis<3;axis++)for(let j=0;j<n;j++,i+=2)arr[j*3+axis]=v.getInt16(i,true)/24000
    return arr
 }
 let seed=832233
 const random=()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
 for(let form=0;form<12;form++){
    const portion=v.getFloat32(i,true),n=v.getUint32(i+4,true),nf=v.getUint32(i+8,true),size=v.getUint32(i+12,true)
    i+=16
    const stem=new T.BufferGeometry()
    stem.setAttribute('position',new T.BufferAttribute(coords(n),3))
    stem.setAttribute('color',new T.BufferAttribute(data.slice(i,i+3*n),3,true));i+=3*n
    stem.setAttribute('botany',new T.BufferAttribute(data.slice(i,i+n).map(t=>t*2),1));i+=n
    const idx=new Uint16Array(nf*3)
    for(let k=0;k<idx.length;k++,i+=2)idx[k]=v.getUint16(i,true)
    stem.setIndex(new T.BufferAttribute(idx,1));stem.computeVertexNormals()
    let spray
    if(size){
       const tips=coords(size)
       spray=new T.BufferGeometry()
       const p=[],uv=[],indices=[],col=[]
       const a=new T.Vector3(),b=new T.Vector3(),o=new T.Vector3()
       const width=[.024,.025,.028,.027,.024,.021,.034,.034][form]
       for(let k=0;k<size;k++){
          const j=k*4
          o.fromArray(tips,k*3)
          const az=Math.atan2(o.z,o.x)+(random()-.5)*2.76
          const lift=(form===4?-.57:.38)+(random()-.5)*1.6
          const r=width*(.64+random()*.73)
          a.set(-Math.sin(az),.85*(random()-.5),Math.cos(az)).normalize().multiplyScalar(r)
          b.set(Math.cos(az)*Math.cos(lift),Math.sin(lift),Math.sin(az)*Math.cos(lift)).multiplyScalar(1.23*r)
          const shade=(.37+random()*.75)*(.51+.61*o.y)
          const hue=.34+random()*.26
          for(const [q,s] of [[-1,-1],[1,-1],[1,1],[-1,1]]){
            p.push(o.x+q*a.x+s*b.x,o.y+q*a.y+s*b.y,o.z+q*a.z+s*b.z)
            col.push(.162*hue*shade,.173*shade,.027*shade)
          }
          uv.push(0,0,1,0,1,1,0,1);indices.push(j,j+2,j+1,j,j+3,j+2)
       }
       spray.setAttribute('position',new T.Float32BufferAttribute(p,3))
       spray.setAttribute('color',new T.Float32BufferAttribute(col,3))
       spray.setAttribute('botany',new T.BufferAttribute(new Uint8Array(size*4).fill(1),1))
       spray.setAttribute('uv',new T.Float32BufferAttribute(uv,2))
       spray.setIndex(indices);spray.computeVertexNormals()
    }
    forms.push({stem,spray,portion,form})
 }
 if(i!==data.length)throw Error('植物索引不完整')
 return {forms,atlas}
}

// A twig and alternate leaflets in local UV coordinates. A separate custom
// depth material is not required, the depth pass reuses the alpha channel.
function sprig(){
 const el=document.createElement('canvas')
 el.width=el.height=128
 const g=el.getContext('2d')
 g.lineCap='round';g.strokeStyle='rgb(96,90,76)';g.lineWidth=2.5
 g.beginPath();g.moveTo(64,126);g.quadraticCurveTo(77,61,60,19);g.stroke()
 function blade(x,y,ex,ey,c,w){
   let dx=ex-x,dy=ey-y
   g.save();g.translate(x,y);g.rotate(Math.atan2(dy,dx));const len=Math.hypot(dx,dy)
   g.beginPath();g.moveTo(0,0);g.quadraticCurveTo(len*.36,-w,len,0);g.quadraticCurveTo(len*.56,w,0,0)
   g.fillStyle='rgb('+[c,c,c].join(',')+')';g.fill()
   g.beginPath();g.moveTo(0,0);g.lineTo(len*.85,0);g.lineWidth=.91;g.stroke();g.restore()
 }
 blade(63,33,58,1,245,14)
 blade(66,47,36,7,197,17);blade(66,52,98,9,224,19)
 blade(69,66,18,26,234,18);blade(69,73,112,34,184,18)
 blade(70,82,11,64,210,21);blade(70,90,123,68,242,19)
 blade(67,101,18,103,175,15);blade(67,108,112,110,214,18)
 return new T.CanvasTexture(el)
}
function crossed(form,h){
 const p=[],u=[],ids=[]
 for(let i=0;i<2;i++){
   const frame=2*form+i,dx=frame%4,dy=3-Math.floor(frame/4)
   const j=i*4
   for(const [s,t] of [[0,0],[1,0],[1,1],[0,1]]){
     const w=(s-.5)/h
     p.push(i===0?w:0,.5+(t-.5)/h,i===0?0:-w)
     u.push((s*.994+.003+dx)/4,(t*.994+.003+dy)/4)
   }
   ids.push(j,j+1,j+2,j,j+2,j+3)
 }
 const geo=new T.BufferGeometry()
 geo.setIndex(ids);geo.setAttribute('position',new T.Float32BufferAttribute(p,3))
 geo.setAttribute('uv',new T.Float32BufferAttribute(u,2))
 return geo
}
function leafView(tex,U){
 const m=new T.MeshBasicMaterial({map:tex,side:T.DoubleSide,alphaTest:.275})
 m.customProgramCacheKey=()=> 'east-crown-pairs'
 m.onBeforeCompile=s=>{
   Object.assign(s.uniforms,U)
   s.vertexShader='uniform float uTime;varying vec3 vPlant;\n'+s.vertexShader.replace('#include <begin_vertex>',`
   #include <begin_vertex>
   vec3 root=instanceMatrix[3].xyz;
   float id=fract(sin(dot(root.xz,vec2(.23,.55)))*7231.67);
   vec3 sight=normalize(cameraPosition-root);
   float high=smoothstep(.33,.98,sight.y);
   transformed.z+=high*(position.y-.21)*-.45;
   transformed.x+=.0053*position.y*position.y*sin(uTime*1.35+id*20.+position.x*7.);
   vPlant=vec3(position.y,id,length(cameraPosition-root));
   `)
   s.fragmentShader='uniform float uTime,uDusk,uRain,uAutumn,uSnow,uSpring,uNight,uVesper; varying vec3 vPlant;\n'+s.fragmentShader.replace('#include <color_fragment>',`
     #include <color_fragment>
     vec3 rgb=diffuseColor.rgb;
     float greenery=smoothstep(-.015,.022,rgb.g-rgb.r*1.024);
     float seed=vPlant.y;
     float tone=.065*rgb.r+.87*rgb.g+.065*rgb.b;
     float spring=uSpring*smoothstep(.57,.61,seed)*greenery;
     float autumn=uAutumn*smoothstep(.08,.35,seed)*greenery;
     rgb=mix(rgb,vec3(3.4,1.42,2.24)*tone,spring);
     rgb=mix(rgb,mix(vec3(2.71,.53,.09),vec3(3.46,1.65,.25),seed)*tone,autumn);
     rgb*=.506+.53*seed;
     float lit=smoothstep(.2,.84,vPlant.x);
     float snow=smoothstep(.01,.27,tone)*uSnow*lit;
     rgb=mix(rgb,vec3(.76,.82,.89),snow);
     rgb*=mix(vec3(1.),vec3(.635,.408,.345),uDusk);
     rgb*=mix(vec3(1.),vec3(.096,.169,.245),uNight);
     rgb*=mix(vec3(1.),vec3(.336,.427,.51),uVesper);
     rgb*=1.-uRain*.33;
     diffuseColor.rgb=rgb;
   `)
 }
 return m
}
export function plantNursery(scene,trees,{forms,atlas},U,compact){
 const leaf=sprig(),view=leafView(atlas,U)
 const frustum=new T.Frustum(),matrix=new T.Matrix4()
 const bins=[],horizon=[]
 function make(g,material,n,tag,cast,receive){
   if(!g)return
   const obj=new T.InstancedMesh(g,material,n)
   obj.castShadow=cast;obj.receiveShadow=receive
   obj.frustumCulled=false;obj.name=tag;obj.count=0
   obj.instanceMatrix.setUsage(T.DynamicDrawUsage)
   scene.add(obj)
   return obj
 }
 const timber=foliarMaterial(U,2)
 const tips=foliarMaterial(U,0);tips.map=leaf;tips.alphaTest=.32
 for(const {stem,spray,portion,form} of forms){
    const set=trees.filter(r=>r[7]===form)
    if(!set.length)continue
    const group={near:make(stem,timber,form<8?Math.min(75,set.length):set.length,'树干与棕榈 '+form,true,true),
       shoots:make(spray,tips,Math.min(75,set.length),'枝叶 '+form,true,true),
       far:form<8?make(crossed(form,portion),view,set.length,'林带 '+form,!compact,false):null}
    group.all=[group.near,group.shoots,group.far].filter(Boolean)
    bins.push(group)
    for(const [x,z,h,k,seed,diameter,base] of set){
      const pose=new T.Matrix4().makeRotationY((seed%628)*.01).scale(new T.Vector3(h,h,h)).setPosition(x,base,z)
      const bound=new T.Sphere(new T.Vector3(x,base+.52*h,z),.73*h)
      horizon.push({group,pose,bound,palm:!group.far})
    }
 }
 const nearest=[],reflection=new T.Sphere()
 function select(camera,all=false,tier=2){
    camera.updateMatrixWorld()
    frustum.setFromProjectionMatrix(matrix.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse))
    const eye=camera.position
    for(const g of bins)for(const item of g.all)item.count=0
    nearest.length=0
    const nearLimit=tier===2?26:tier===1?19:12
    // Retain the cheap canopy atlas from the high altitude camera.
    const horizonSquared=Math.max(3100000,Math.min(11800000,5.1*eye.y*eye.y))
    for(const item of horizon){
      const {pose,bound,group:g,palm}=item
      const d=eye.distanceToSquared(bound.center)
      if(d>horizonSquared)continue
      if(!all&&d>100&&!frustum.intersectsSphere(bound)){
         reflection.copy(bound)
         reflection.center.y=.34-bound.center.y
         if(!frustum.intersectsSphere(reflection)){
            // Keep nearby silhouettes to cast shadows, reserving the full
            // sprigs and folded leaves for trees the visitor can see.
            if(!palm&&d<1795)g.far.setMatrixAt(g.far.count++,pose)
            continue
         }
      }
      if(palm){
         if(d<(tier===2?451000:tier===1?138000:77500))g.near.setMatrixAt(g.near.count++,pose)
      }else if(d<nearLimit*nearLimit){
         item.d=d;nearest.push(item)
      }else g.far.setMatrixAt(g.far.count++,pose)
    }
    nearest.sort((a,b)=>a.d-b.d)
    const max=tier===2?16:tier===1?9:5
    for(let j=0;j<nearest.length;j++){
       const {pose,group:g}=nearest[j]
       if(j<max){
          g.near.setMatrixAt(g.near.count++,pose)
          g.shoots.setMatrixAt(g.shoots.count++,pose)
       }else g.far.setMatrixAt(g.far.count++,pose)
    }
    for(const g of bins)for(const item of g.all){
       item.visible=item.count>0
       if(item.visible){
          item.instanceMatrix.clearUpdateRanges()
          item.instanceMatrix.addUpdateRange(0,item.count*16)
          item.instanceMatrix.needsUpdate=true
       }
    }
 }
 return {select,count:bins.reduce((n,g)=>n+g.all.length,0)}
}
