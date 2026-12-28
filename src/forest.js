import * as T from 'three'

function random(seed){
 return ()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
}
// Each crown is made of textured branch clusters in three dimensions.
// The textures below are generated on-device and have no external dependencies.
function canopy(type) {
 const canvas=document.createElement('canvas')
 canvas.width=canvas.height=384
 const c=canvas.getContext('2d'),r=random(327+type)
 c.translate(192,192);c.scale(type===3?.72:.64,type===3?.83:.66);c.translate(-192,-192)
 c.lineCap='round'
 function twig(x,y,tx,ty,w,tone){
   c.lineWidth=w;c.strokeStyle='rgb('+[tone,tone,tone].join(',')+')'
   c.beginPath();c.moveTo(x,y);c.quadraticCurveTo((x+tx)*.5+(r()-.5)*9,(y+ty)*.5,tx,ty);c.stroke()
 }
 function leaf(x,y,w,h,a,l){
   c.fillStyle='rgb('+[l,l,l].join(',')+')'
   c.beginPath();c.ellipse(x,y,w,h,a,0,6.29);c.fill()
 }
 const tips=[]
 // Off-axis shoots branch twice before the leaf clusters. Keep gaps between shoots.
 function fork(x,y,len,a,depth,vitality){
    const tx=x+len*Math.sin(a),ty=y-len*Math.cos(a)
    twig(x,y,tx,ty,depth*1.12+.68,72+depth*6)
    if(depth===0){
      const sy=(1-ty/386)*86+67+r()*44
      tips.push([tx,ty,a,sy,vitality])
      return
    }
    const count=depth===3?4:3
    for(let k=0;k<count;k++){
      const q=.29+k*(.63/(count-1))
      const slope=k%2?1:-1
      const angle=k===count-1?(r()-.5)*.43:slope*(.56+r()*.96)
      fork(x+(tx-x)*q,y+(ty-y)*q,len*(.44+r()*.37),a*.86+angle,depth-1,vitality)
    }
 }
 if(type===3){
   for(let j=0;j<15;j++){
     const t=j/15,sign=j%2?1:-1
     fork(192,33+t*237,(33+t*83)*(.77+.28*r()),sign*(1.62+r()*.51),2,.72)
   }
   twig(192,359,192,18,4,80)
 }else{
   for(let j=0;j<7;j++){
     const a=j*2.39996+r()*.49
     const x=192+Math.sin(a)*76,y=182-Math.cos(a)*74
     twig(186,268,x,y,4,69)
     fork(x,y,66+31*r(),a,3,.73+.48*r())
   }
 }
 tips.sort((a,b)=>b[1]-a[1])
 for(const [x,y,phi,level,k] of tips){
   for(let i=0;i<29;i++){
     const a=2.39996*i+phi,u=14*Math.cos(a)*r(),v=22*Math.sin(a)*r()
     const tx=x+u,ty=y+v
     const light=level*(.55+.61*r()-.009*v)
     if(i%5===0)twig(x,y,tx,ty,1.2,light*.61)
     leaf(tx,ty,(type===3?.94:1.58)+k*r()*1.88,3.05+k*r()*5.32,phi+1.36*Math.sin(i),light)
   }
 }
 const map=new T.CanvasTexture(canvas)
 map.colorSpace=T.NoColorSpace;map.anisotropy=2
 return map
}
function leaves(type,U) {
 const m=new T.MeshBasicMaterial({map:canopy(type),side:T.DoubleSide,alphaTest:.29})
 m.customProgramCacheKey=()=> 'jxust-foliage-'+type
 m.onBeforeCompile=shader=>{
  Object.assign(shader.uniforms,U)
  shader.vertexShader='attribute vec4 aTree; uniform float uTime; varying vec3 vCanopy,vCrown; varying float vRandom,vPlant;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
   #include <begin_vertex>
   vec3 root=instanceMatrix[3].xyz;
   vRandom=fract(sin(root.x*.37+root.z)*465.32);
   vec4 world=instanceMatrix*vec4(position,1.);
   world.x+=.049*uv.y*sin(1.24*uTime+world.z+root.x*.142);
   vCanopy=world.xyz;
   vCrown=(world.xyz-vec3(aTree.x,aTree.z*.625,aTree.y))/aTree.z;
   vPlant=aTree.w;
   transformed+=vec3(.019*uv.y*sin(1.17*uTime+root.x+world.z),0.,0.);
  `)
  shader.fragmentShader=`
  uniform float uSnow,uNight,uDusk,uRain,uSpring,uAutumn;
  varying vec3 vCanopy,vCrown; varying float vRandom,vPlant;
  uniform vec3 uSun;
  `+shader.fragmentShader.replace('#include <color_fragment>',`
   #include <color_fragment>
   float variation=.74*vPlant+.26*vRandom;
   vec3 cap=normalize(vCrown+vec3(.0001));
   float exposure=.49+.64*max(.0,dot(cap,uSun))+.37*smoothstep(-.24,.33,vCrown.y);
   float lightness=clamp((vMapUv.y*.56+.72+vRandom*.21)*exposure,.24,1.67);
   vec3 color=diffuseColor.rgb*lightness;
   float tone=diffuseColor.g*lightness;
   ${type===3?`color*=vec3(.69,.77,1.15);`:`color=mix(color,vec3(2.72,.88,1.79)*tone,uSpring*smoothstep(.37,.57,variation));
   color=mix(color,mix(vec3(2.85,.26,.071),vec3(2.67,1.38,.102),variation)*tone,uAutumn*.94);`}
   color=mix(color,vec3(.83,.88,.94)*(.69+.53*tone),uSnow*smoothstep(.36,.92,vMapUv.y+vRandom*.4));
   color*=mix(vec3(1.),vec3(.63,.48,.43),uDusk);
   color*=mix(vec3(1.),vec3(.077,.12,.236),uNight);
   color*=1.-uRain*.36;
   diffuseColor.rgb=color;
  `)
 }
 return m
}
export function plantForest(scene,trees,U,compact) {
 const groups=[[],[],[],[]]
 const stems=[]
 const rnd=random(724),m=new T.Matrix4(),color=new T.Color()
 const vector=new T.Vector3(),q=new T.Quaternion(),s=new T.Vector3()
 const normal=new T.Vector3(0,1,0)
 function trunk(x,z,h,l,xx,zz,end,r){
    const d=new T.Vector3(xx-x,end-l,zz-z)
    q.setFromUnitVectors(normal,d.clone().normalize())
    m.compose(vector.set((x+xx)/2,(end+l)/2,(z+zz)/2),q,s.set(r,d.length(),r))
    stems.push(m.clone())
 }
 let plant
 function add(k,x,y,z,w,h,t,pitch,c) {
    q.setFromEuler(new T.Euler(pitch,t,0,'YXZ'))
    m.compose(vector.set(x,y,z),q,s.set(w,h,1))
    groups[k].push([m.clone(),c.clone(),plant])
 }
 for (const [x,z,h,k,seed,span,y0=0] of trees) {
   const a=seed*.005
   plant=[x,z,h,(seed%2593)/2593]
   trunk(x,z,h,y0,x,z,y0+h*.765,h*.018)
   {
     const count=compact?8:14,hue=(seed%1024)/1024
     color.setHSL(.198+hue*.066,.285+hue*.175,.219+hue*.11,T.SRGBColorSpace)
     if(k===3)color.setHex(0x3b723e)
     if(k===1)color.setHSL(.176+hue*.061,.38,.363,T.SRGBColorSpace)
     for(let j=0;j<count;j++){
       const t=a+j*2.39996
       const ring=j/(count-1),r=k===3?.05*h*(1-ring):h*(.21-.13*ring)*(.72+.69*rnd())
       const ty=y0+h*(k===3?.36+.54*ring:.504+ring*.291+rnd()*.114)
       const dx=x+Math.cos(t)*r,dz=z+Math.sin(t)*r
       const w=k===3?.64-ring*.34:.452+.246*rnd()
       add(k,dx,ty,dz,h*w,h*w*(k===3?1.39:.78+plant[3]*.32),-t+1.57,j%3===0?1.06:.22+.43*rnd(),color.clone().multiplyScalar(.71+.81*ring))
       if(j<(compact?3:5)&&k!==3){
          const base=y0+h*(.28+.049*j)
          trunk(x,z,h,base,dx,dz,ty,h*.0066)
          if(!compact&&j<2)trunk((x+dx)*.5,(z+dz)*.5,h,.5*(base+ty),dx-Math.sin(t)*h*.13,dz+Math.cos(t)*h*.13,ty+h*.06,h*.0038)
       }
     }
   }
 }
 const bark=new T.InstancedMesh(new T.CylinderGeometry(.52,1,1,compact?4:6),new T.MeshLambertMaterial({color:0x725a41}),stems.length)
 stems.forEach((v,j)=>bark.setMatrixAt(j,v))
 bark.castShadow=!compact;bark.receiveShadow=true
 scene.add(bark)
 const items=[bark]
 groups.forEach((row,k)=>{
   if(!row.length)return
   const geom=new T.PlaneGeometry(1,1)
   geom.setAttribute('aTree',new T.InstancedBufferAttribute(new Float32Array(row.flatMap(v=>v[2])),4))
   const mesh=new T.InstancedMesh(geom,leaves(k,U),row.length)
   row.forEach(([m,c],i)=>{mesh.setMatrixAt(i,m);mesh.setColorAt(i,c)})
   mesh.castShadow=true
   mesh.name='Canopy '+k
   items.push(mesh);scene.add(mesh)
 })
 return items
}
export function lightPoints(scene,lights,U,lanterns=[],measured){
 const positions=measured||lights.map(([x,z,a])=>[x+Math.cos(a)*1.1,6.84,z+Math.sin(a)*1.1])
 if(!measured){
 for(let i=0;i<30;i++){
   const a=i*Math.PI/15
   positions.push([Math.cos(a)*78,1.1,Math.sin(a)*78])
 }
 for(const [x,z,h] of lanterns)positions.push([x,h,z])
 for(let i=-2;i<=2;i++){
   const d=8.45*i
   for(const side of [-1,1]){
     positions.push([d,21.24,49.14*side],[49.14*side,21.24,d])
     if(Math.abs(i)===1)positions.push([30.92*i,21.44,47.4*side],[47.4*side,21.44,30.92*i])
   }
 }
 }
 const geometry=new T.BufferGeometry()
 geometry.setAttribute('position',new T.Float32BufferAttribute(positions.flat(),3))
 const m=new T.ShaderMaterial({uniforms:U,transparent:true,depthWrite:false,blending:T.AdditiveBlending,
  vertexShader:`
  #include <common>
  #include <logdepthbuf_pars_vertex>
  void main(){
    vec4 p=modelViewMatrix*vec4(position,1.);
    p.xyz-=normalize(p.xyz)*min(length(p.xyz)*.06,.78);
    gl_Position=projectionMatrix*p;
    gl_PointSize=clamp(3720./-p.z,4.,115.);
    #include <logdepthbuf_vertex>
  }`,fragmentShader:`
  #include <common>
  #include <logdepthbuf_pars_fragment>
  uniform float uNight,uDusk,uVesper;
  void main(){
    #include <logdepthbuf_fragment>
    float r=length(gl_PointCoord-.5);
    float opacity=(exp(-r*9.)*.88+exp(-r*34.)*2.6)*max(smoothstep(.52,.94,uDusk)*.52,uNight);
    gl_FragColor=vec4(mix(vec3(1.,.71,.37),vec3(1.,.91,.76),uVesper),opacity);
    #include <colorspace_fragment>
  }`})
 const obj=new T.Points(geometry,m)
 obj.renderOrder=3;scene.add(obj)
 return obj
}

// Reusable foliage cards. A clump uses two or three different azimuths,
// with a sloped top layer so flowerbeds read from the air as well.
function understoryTexture(kind){
 const strip=document.createElement('canvas')
 strip.width=strip.height=256
 const ctx=strip.getContext('2d')
 const randomize=random(4186+kind)
 const leaf=(x,y,h,w,a)=>{
   ctx.beginPath();ctx.ellipse(x,y,w,h,a,0,Math.PI*2);ctx.fill()
 }
 if(kind<2||kind===4){
    for(let i=0;i<122;i++){
      const a=randomize()*Math.PI*2,r=Math.sqrt(randomize())*.94
      const x=128+Math.cos(a)*r*112,y=135+Math.sin(a)*r*108
      const light=.42+randomize()*.4+(1-y/256)*.33
      ctx.fillStyle='rgb('+[64*light,98*light,30*light].join(',')+')'
      leaf(x,y,14,13,a)
      for(let k=0;k<44;k++){
        const t=randomize()*Math.PI*2,d=Math.sqrt(randomize())*16
        const dx=d*Math.cos(t),dy=d*Math.sin(t)
        const l=light*(.63+randomize()*.65-dy*.024)
        ctx.fillStyle='rgb('+[95*l,143*l,48*l].join(',')+')'
        leaf(x+dx,y+dy,randomize()*5+1,randomize()*2.8+1,t)
      }
      if(kind===1&&randomize()>.27){
        for (let j=0;j<5;j++){
          ctx.fillStyle=['#ed939a','#f5b9a5','#f05b6e','#ffdfd1'][Math.floor(randomize()*4)]
          leaf(x+randomize()*16-8,y+randomize()*11-15,3.8,2.1,a)
        }
      }
    }
 }else{
    for(let i=0;i<520;i++){
       const a=randomize()*6.28,r=Math.sqrt(randomize())
       const x=128+Math.cos(a)*r*91,y=244+Math.sin(a)*r*12
       const h=(.35+.65*randomize())*(260-.65*Math.abs(x-128))
       const dx=26*(randomize()-.5)+(x-128)*randomize()*.51
       const w=kind===2?2.5:3.6
       const l=randomize()*.99+.48
       ctx.fillStyle='rgb('+[92*l,(132+kind*3)*l,47*l].join(',')+')'
       ctx.beginPath();ctx.moveTo(x-w,y);ctx.quadraticCurveTo(x,y-h*.73,x+dx,y-h)
       ctx.quadraticCurveTo(x+w*1.2,y-h*.74,x+w,y);ctx.closePath();ctx.fill()
       if(kind===2&&i%12===0){ctx.fillStyle='#b89c62';leaf(x+dx,y-h,11,1.8,dx/h)}
    }
 }
 const map=new T.CanvasTexture(strip)
 map.colorSpace=T.SRGBColorSpace;map.anisotropy=2
 return map
}
export function plantBeds(scene,beds,U,compact) {
 const streams=[]
 const sets=[[],[],[],[],[]],r=random(601)
 for(const [x,z,h,w,k,base] of beds){
    const a=r()*Math.PI
    const layers=compact?2:3
    for(let i=0;i<layers;i++){
      const tilt=k<2||k===4?(i===2?1.364:.29):.36
      const m=new T.Matrix4().makeRotationFromEuler(new T.Euler(tilt,a+Math.PI*i/layers,0,'YXZ'))
      m.scale(new T.Vector3(w*(1+r()*.28),i===2&&(k<2||k===4)?w:h*1.18,1))
      m.setPosition(x,base+h*(i===2?.62:.49),z)
      const shade=.66+r()*.49
      sets[k].push([m,new T.Color(shade*(.81+r()*.32),shade,shade*(.7+r()*.55))])
    }
 }
 const geo=new T.PlaneGeometry()
 for(const [kind,set] of sets.entries()){
   if(!set.length)continue
   const material=new T.MeshLambertMaterial({map:understoryTexture(kind),color:kind===4?0xab6473:0xffffff,alphaTest:.37,side:T.DoubleSide})
   material.customProgramCacheKey=()=> 'beds-v1'
   material.onBeforeCompile=shader=>{
     Object.assign(shader.uniforms,U)
     shader.vertexShader='uniform float uTime;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
      #include <begin_vertex>
      transformed.x+=.043*uv.y*uv.y*sin(uTime*1.86+instanceMatrix[3].x+.35*instanceMatrix[3].z);
     `)
     shader.fragmentShader='uniform float uSnow,uAutumn,uSpring;\n'+shader.fragmentShader.replace('#include <color_fragment>',`
      #include <color_fragment>
      float h=vMapUv.y;
      diffuseColor.rgb*=.52+.84*h;
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.418,.174,.014)*(.44+h*.51),uAutumn*.55);
      diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.89,.93,1.),uSnow*smoothstep(.32,.85,h));
     `)
   }
   const mesh=new T.InstancedMesh(geo,material,set.length)
   // Keep each planting bed contiguous, so a whole tile can be copied
   // with two typed-array writes instead of uploading every shrub.
   const tiles=new Map()
   for(const [m,tint] of set){
      const {12:x,14:z}=m.elements
      const i=Math.floor(x/48),j=Math.floor(z/48),key=i*32768+j
      if(!tiles.has(key))tiles.set(key,{list:[],sphere:new T.Sphere(new T.Vector3(i*48+24,2,j*48+24),46)})
      tiles.get(key).list.push([m,tint])
   }
   const entries=[]
   let end=0
   for(const {list,sphere} of tiles.values()){
      const start=end
      for(const [matrix,color] of list){mesh.setMatrixAt(end,matrix);mesh.setColorAt(end,color);end++}
      entries.push({sphere,start,end})
   }
   mesh.frustumCulled=false
   mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
   mesh.instanceColor.setUsage(T.DynamicDrawUsage)
   streams.push({mesh,entries,matrices:mesh.instanceMatrix.array.slice(),colors:mesh.instanceColor.array.slice()})
   mesh.name='Garden '+kind
   mesh.castShadow=!compact;mesh.receiveShadow=true
   scene.add(mesh)
 }
 const frustum=new T.Frustum(),projection=new T.Matrix4()
 return function select(camera,all=false){
    camera.updateMatrixWorld()
    frustum.setFromProjectionMatrix(projection.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse))
    for(const {mesh,entries,matrices,colors} of streams){
       const ma=mesh.instanceMatrix,ca=mesh.instanceColor
       let count=0
       for(const {sphere,start,end} of entries){
          if(!all&&!frustum.intersectsSphere(sphere))continue
          ma.array.set(matrices.subarray(16*start,16*end),16*count)
          ca.array.set(colors.subarray(3*start,3*end),3*count)
          count+=end-start
       }
       mesh.count=count
       mesh.visible=count>0
       if(count){
         ma.clearUpdateRanges();ca.clearUpdateRanges()
         ma.addUpdateRange(0,count*16);ca.addUpdateRange(0,count*3)
         ma.needsUpdate=ca.needsUpdate=true
       }
    }
 }
}
