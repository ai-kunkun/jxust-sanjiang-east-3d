import * as T from 'three'

function random(seed){
 return ()=>((seed=(Math.imul(seed,1664525)+1013904223)>>>0)/4294967296)
}
// Each crown is made of textured branch clusters in three dimensions.
// The textures below are generated on-device and have no external dependencies.
function canopy(type) {
 const canvas=document.createElement('canvas')
 canvas.width=canvas.height=256
 const c=canvas.getContext('2d'),r=random(327+type)
 function leaf(x,y,w,h,a,l){
  c.fillStyle='rgb('+l+','+l+','+l+')'
  c.beginPath();c.ellipse(x,y,w,h,a,0,6.29);c.fill()
 }
 if(type===2){
   for(let side of [-1,1]){
     for(let i=0;i<72;i++){
        const t=i/71,y=250-t*240
        const w=(26+74*Math.sin(Math.pow(t,.83)*Math.PI))*(.8+r()*.22)
        c.beginPath();c.moveTo(128,y);c.lineTo(128+side*w,y-15-t*16);c.lineTo(128+side*w*.125,y-7);c.closePath()
        const green=Math.floor(100+r()*123)
        c.fillStyle='rgb('+green+','+green+','+green+')';c.fill()
     }
   }
   c.fillStyle='#a8a8a8';c.fillRect(125,4,6,251)
 }else{
   const clusters=[]
   for(let j=0;j<78;j++){
     const t=r()*6.28,R=Math.sqrt(r())*87
     let x=128+Math.cos(t)*R,y=128+Math.sin(t)*R
     if(type===3){y=120+Math.sin(t)*R*1.13;x=128+Math.cos(t)*R*(y/221)}
     clusters.push([x,y])
   }
   clusters.sort((a,b)=>b[1]-a[1])
   for(const [x,y] of clusters) {
     const k=125+75*(1-y/256)+r()*41
     leaf(x,y,16,14,0,k*.71)
     for(let l=0;l<65;l++){
       const a=r()*6.28,d=Math.sqrt(r())*29
       const u=Math.cos(a)*d,v=Math.sin(a)*d
       leaf(x+u,y+v,1+r()*3.7,1.4+r()*6,a,Math.floor(k*(.72+r()*.42)-v*.79))
     }
   }
 }
 const map=new T.CanvasTexture(canvas)
 map.colorSpace=T.NoColorSpace;map.anisotropy=2
 return map
}
function leaves(type,U) {
 const m=new T.MeshBasicMaterial({map:canopy(type),side:T.DoubleSide,alphaTest:.4})
 m.customProgramCacheKey=()=> 'jxust-foliage-'+type
 m.onBeforeCompile=shader=>{
  Object.assign(shader.uniforms,U)
  shader.vertexShader='uniform float uTime; varying vec3 vCanopy; varying float vRandom;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
   #include <begin_vertex>
   vec3 root=instanceMatrix[3].xyz;
   vRandom=fract(sin(root.x*.37+root.z)*465.32);
   vec4 world=instanceMatrix*vec4(position,1.);
   world.x+=.049*uv.y*sin(1.24*uTime+world.z+root.x*.142);
   vCanopy=world.xyz;
   transformed+=vec3(.019*uv.y*sin(1.17*uTime+root.x+world.z),0.,0.);
  `)
  shader.fragmentShader=`
  uniform float uSnow,uNight,uDusk,uRain,uSpring,uAutumn;
  varying vec3 vCanopy; varying float vRandom;
  `+shader.fragmentShader.replace('#include <color_fragment>',`
   #include <color_fragment>
   float variation=fract(sin(floor(vCanopy.x*.31)+floor(vCanopy.z*.31)*45.)*411.1801);
   float lightness=clamp(vMapUv.y*.67+.64+vRandom*.21,.28,1.47);
   vec3 color=diffuseColor.rgb*lightness;
   float tone=diffuseColor.g*lightness;
   ${type===2?`color*=vec3(.85,1.03,.86);`:type===3?`color*=vec3(.69,.77,1.15);`:`color=mix(color,vec3(2.72,.88,1.79)*tone,uSpring*smoothstep(.37,.57,variation));
   color=mix(color,mix(vec3(2.85,.26,.071),vec3(2.67,1.38,.102),variation)*tone,uAutumn*.94);`}
   color=mix(color,vec3(.83,.88,.94)*(.69+.53*tone),uSnow*smoothstep(.36,.92,vMapUv.y+vRandom*.4));
   color*=mix(vec3(1.),vec3(1.12,.68,.46),uDusk);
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
 function add(k,x,y,z,w,h,t,pitch,c) {
    q.setFromEuler(new T.Euler(pitch,t,0,'YXZ'))
    m.compose(vector.set(x,y,z),q,s.set(w,h,1))
    groups[k].push([m.clone(),c.clone()])
 }
 for (const [x,z,h,k,seed] of trees) {
   const a=seed*.005
   trunk(x,z,h,0,x,z,h*(k===2?.83:.72),h*(k===2?.018:.016))
   if(k===2){
     const count=compact?11:17
     for(let i=0;i<count;i++){
       const t=a+i*2.4;const w=h*(.27+rnd()*.11)
       const tilt=.55+1.57*i/count
       color.setHex(i%2?0x406a26:0x769030)
       add(k,x+Math.sin(t)*w*.44*Math.sin(tilt),h*.79+w*.42*Math.cos(tilt),z+Math.cos(t)*w*.44*Math.sin(tilt),
         w*.34,w*1.23,t,tilt,color)
     }
   }else {
     const count=compact?6:10, hue=(seed%1024)/1024
     color.setHSL(.203+hue*.072,.34+hue*.155,.239+hue*.081,T.SRGBColorSpace)
     if(k===3)color.setHex(0x3b723e)
     if(k===1)color.setHSL(.215+hue*.046,.47,.39,T.SRGBColorSpace)
     for(let j=0;j<count;j++){
       const t=a+j*2.39996
       const ring=j/(count-1),r=k===3?.05*h*(1-ring):h*(.22-.12*ring)
       const ty=h*(k===3?.36+.54*ring:.54+ring*.285)
       const dx=x+Math.cos(t)*r,dz=z+Math.sin(t)*r
       const w=k===3?.69-ring*.36:.53+.14*rnd()
       add(k,dx,ty,dz,h*w,h*w*(k===3?1.5:.93),-t+1.57,j%3===0?.93:.18+.31*rnd(),color.clone().multiplyScalar(.69+.82*ring))
       if(j<2&&k!==3&&!compact)trunk(x,z,h,h*(.29+.08*j),dx,dz,ty,h*.0064)
     }
   }
 }
 const bark=new T.InstancedMesh(new T.CylinderGeometry(.52,1,1,compact?4:6),new T.MeshLambertMaterial({color:0x725a41}),stems.length)
 stems.forEach((v,j)=>bark.setMatrixAt(j,v))
 bark.castShadow=!compact;bark.receiveShadow=true
 scene.add(bark)
 const items=[bark]
 groups.forEach((row,k)=>{
   let geom=new T.PlaneGeometry(1,1)
   if(k===2){
     geom=new T.PlaneGeometry(1,1,1,6)
     const pos=geom.attributes.position
     for(let i=0;i<pos.count;i++)pos.setZ(i,.19-.76*pos.getY(i)**2)
   }
   const mesh=new T.InstancedMesh(geom,leaves(k,U),row.length)
   row.forEach(([m,c],i)=>{mesh.setMatrixAt(i,m);mesh.setColorAt(i,c)})
   mesh.castShadow=true
   mesh.name='Canopy '+k
   items.push(mesh);scene.add(mesh)
 })
 return items
}
export function lightPoints(scene,lights,U){
 const positions=lights.map(([x,z,a])=>[x+Math.cos(a)*1.1,6.84,z+Math.sin(a)*1.1])
 for(let i=0;i<30;i++){
   const a=i*Math.PI/15
   positions.push([Math.cos(a)*78,1.1,Math.sin(a)*78])
 }
 const geometry=new T.BufferGeometry()
 geometry.setAttribute('position',new T.Float32BufferAttribute(positions.flat(),3))
 const m=new T.ShaderMaterial({uniforms:U,transparent:true,depthWrite:false,blending:T.AdditiveBlending,
  vertexShader:`
  #include <common>
  #include <logdepthbuf_pars_vertex>
  void main(){
    vec4 p=modelViewMatrix*vec4(position,1.);
    gl_Position=projectionMatrix*p;
    gl_PointSize=clamp(2900./-p.z,4.,106.);
    #include <logdepthbuf_vertex>
  }`,fragmentShader:`
  #include <common>
  #include <logdepthbuf_pars_fragment>
  uniform float uNight,uDusk;
  void main(){
    #include <logdepthbuf_fragment>
    float r=length(gl_PointCoord-.5);
    float opacity=(exp(-r*9.)*.88+exp(-r*34.)*2.6)*max(uDusk*.67,uNight);
    gl_FragColor=vec4(1.,.71,.37,opacity);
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
 if(kind<2){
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
 const sets=[[],[],[],[]],r=random(601)
 for(const [x,z,h,w,k,base] of beds){
    const a=r()*Math.PI
    const layers=compact?2:3
    for(let i=0;i<layers;i++){
      const tilt=k<2?(i===2?1.364:.29):.36
      const m=new T.Matrix4().makeRotationFromEuler(new T.Euler(tilt,a+Math.PI*i/layers,0,'YXZ'))
      m.scale(new T.Vector3(w*(1+r()*.28),i===2&&k<2?w:h*1.18,1))
      m.setPosition(x,base+h*(i===2?.62:.49),z)
      const shade=.66+r()*.49
      sets[k].push([m,new T.Color(shade*(.81+r()*.32),shade,shade*(.7+r()*.55))])
    }
 }
 const geo=new T.PlaneGeometry()
 for(const [kind,set] of sets.entries()){
   if(!set.length)continue
   const material=new T.MeshLambertMaterial({map:understoryTexture(kind),alphaTest:.37,side:T.DoubleSide})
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
   set.forEach(([matrix,color],i)=>{mesh.setMatrixAt(i,matrix);mesh.setColorAt(i,color)})
   mesh.name='Garden '+kind
   mesh.castShadow=!compact;mesh.receiveShadow=true
   scene.add(mesh)
 }
}
