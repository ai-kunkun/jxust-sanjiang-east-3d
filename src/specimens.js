// The same metre-normalized plant meshes are linked in the .blend and here.
import * as T from 'three'
import {gunzipSync} from 'fflate'

export async function readPlants(url) {
 const raw=url.startsWith('data:')?Uint8Array.from(atob(url.split(',')[1]),c=>c.charCodeAt(0)):
    new Uint8Array(await fetch(url).then(r=>{if(!r.ok)throw Error('庭院植被下载失败');return r.arrayBuffer()}))
 const a=raw[0]===31?gunzipSync(raw):raw
 const view=new DataView(a.buffer,a.byteOffset,a.byteLength)
 if(view.getUint32(0)!==0x4a584c31)throw Error('植物网格头不匹配')
 const entries=[]
 const color=new T.Color()
 let i=4
 while(i<a.length){
    const kind=a[i++],variant=a[i++],n=view.getUint16(i,true),count=view.getUint32(i+2,true)
    i+=6
    const g=new T.BufferGeometry()
    const p=new Float32Array(n*3),c=new Float32Array(n*3),l=new Float32Array(n)
    for(let j=0;j<n;j++,i+=10){
      for(let k=0;k<3;k++)p[j*3+k]=view.getInt16(i+2*k,true)/20000
      color.setRGB(a[i+6]/255,a[i+7]/255,a[i+8]/255,T.SRGBColorSpace).toArray(c,j*3)
      l[j]=a[i+9]
    }
    const indices=new Uint16Array(count)
    for(let j=0;j<count;j++,i+=2)indices[j]=view.getUint16(i,true)
    g.setIndex(new T.BufferAttribute(indices,1))
    g.setAttribute('position',new T.BufferAttribute(p,3))
    g.setAttribute('color',new T.BufferAttribute(c,3))
    g.setAttribute('botany',new T.BufferAttribute(l,1))
    g.computeVertexNormals()
    entries.push({kind,variant,g})
 }
 return entries
}
export function foliarMaterial(U,kind){
 const m=new T.MeshLambertMaterial({vertexColors:true,side:T.DoubleSide})
 m.customProgramCacheKey=()=> 'specimen-'+kind
 m.onBeforeCompile=s=>{
    Object.assign(s.uniforms,U)
    s.vertexShader='uniform float uTime;attribute float botany;varying vec4 branch;varying float stage;\n'+s.vertexShader.replace('#include <begin_vertex>',`
      #include <begin_vertex>
      vec3 anchor=instanceMatrix[3].xyz;
      vec3 p=position;
      float phase=anchor.x*.171+anchor.z*.412;
      float w=sin(uTime*1.41+phase+p.z*6.);
      transformed.x+=.0067*w*p.y*p.y;
      transformed.y+=.0036*cos(uTime*1.87+phase+p.z*21.)*step(.5,botany);
      branch=vec4(p,fract(phase*19.11));
      stage=botany;
    `)
    s.fragmentShader='uniform float uSpring,uAutumn,uSnow,uNight,uDusk;varying vec4 branch;varying float stage;\n'+s.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      float seed=branch.w;
      if(stage>.5){
        float lift=.45+.83*smoothstep(.42,1.,branch.y)+.18*seed;
        float warm=diffuseColor.g;
        if(stage<1.5){
          float leaf=fract(sin(dot(floor(branch.xyz*45.),vec3(3.25,7.71,12.93))+seed)*153.2);
          if(leaf<max(uSnow*.79,uAutumn*${kind===4?'.43':'.17'})) discard;
          vec3 flame=mix(vec3(1.27,.24,.06),vec3(2.1,.99,.16),seed);
          diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.88,.44,.22),flame,leaf)*warm,uAutumn*.94);
          diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.89,.49,.52),vec3(1.,.82,.68),leaf),
                         uSpring*smoothstep(.44,.52,seed)*smoothstep(.53,.63,leaf));
        }else{
          diffuseColor.rgb*=mix(vec3(.73,.8,.88),vec3(1.16,1.02,.92),seed);
        }
        diffuseColor.rgb*=lift;
        diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.93,.97,.98),uSnow*smoothstep(.52,.9,branch.y)*.94);
      }else{
        float sheath=mod(branch.y*63.+.15*sin(branch.z*210.),1.);
        diffuseColor.rgb*=.69+.45*smoothstep(.036,.277,sheath);
      }
    `).replace('#include <opaque_fragment>',`
      if(stage>.5)outgoingLight+=diffuseColor.rgb*.23*(1.-.81*uNight);
      #include <opaque_fragment>
    `)
 }
 return m
}
export function plantSpecimens(scene,trees,templates,U,compact){
 const batches=[]
 const frustum=new T.Frustum(),matrix=new T.Matrix4()
 for(const {kind,variant,g} of templates){
   const group=trees.filter(p=>p[3]===kind&&p[4]%2===variant)
   if(!group.length)continue
   const mesh=new T.InstancedMesh(g,foliarMaterial(U,kind),group.length)
   const rows=group.map(([x,z,h,k,seed,span,base=0])=>{
     const w=(.85+(seed%301)*.001)*h
     const m=new T.Matrix4().makeRotationY((seed%628)*.01).scale(new T.Vector3(w,h,w)).setPosition(x,base,z)
     return {m,s:new T.Sphere(new T.Vector3(x,base+.51*h,z),.63*h+.25)}
   })
   mesh.frustumCulled=false
   mesh.castShadow=!compact;mesh.receiveShadow=true
   mesh.name='Specimen '+kind+'.'+variant
   mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
   batches.push({mesh,rows})
   scene.add(mesh)
 }
 function select(camera,all=false){
    camera.updateMatrixWorld()
    frustum.setFromProjectionMatrix(matrix.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse))
    const v=camera.position
    for(const {mesh,rows} of batches){
       let i=0
       for(const {m,s} of rows) {
          if(!all&&!frustum.intersectsSphere(s)&&v.distanceToSquared(s.center)>13400)continue
          mesh.setMatrixAt(i++,m)
       }
       mesh.count=i
       mesh.instanceMatrix.needsUpdate=true
    }
 }
 return {select,count:batches.length}
}
