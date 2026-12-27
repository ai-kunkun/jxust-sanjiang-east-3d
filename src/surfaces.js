import * as T from 'three'
import { Reflector } from 'three/examples/jsm/objects/Reflector.js'
import { skyUniforms } from './climate.js'

const table = {
 grass:1,green:1,lawn:1,marsh:1,hedge:2,shrub:2,bush:2,stone:3,sand:4,cream:4,mortar:4,brick:4,
 pale:5,paving:5,stripe:5,concrete:5,path:5,asphalt:6,tile:7,slate:7,
 glass:8,curtain:8,pane:8,greenGlass:8,contextWin:8,lamp:9,field:10,mow:10,track:10,
 court:10,tennis:10,water:11,river:11,pool:11,inscription:12,ruby:13,red:13,ivory:14,silver:14
}
const header=skyUniforms+`
varying vec3 vWorld,vSurface;
uniform sampler2D uGround;
uniform float uKind,uShadowLive;
float random2(vec2 p){return fract(sin(dot(p,vec2(41.63,73.16)))*14979.356);}
float grout(vec2 q,float thickness) {
   vec2 d=abs(fract(q+.5)-.5)/max(fwidth(q),vec2(.0001));
   return 1.-min(1.,min(d.x,d.y)/thickness);
}
`
const coloring=`
vec3 p=vWorld;
vec3 ns=normalize(vSurface);
vec3 norm=abs(ns);
vec3 V=normalize(cameraPosition-p);
float dist=length(cameraPosition-p);
float top=max(ns.y,0.);
float kind=uKind;
vec2 plan=norm.y>.64?p.xz:(norm.x>norm.z?p.zy:p.xy);
vec3 grain=texture2D(uNoise,plan*.135).rgb;
float speck=texture2D(uNoise,plan*.46).g;
float coarse=texture2D(uNoise,plan*.018).r;
float ao=1.;
float lit=0.;
float mist=1.-smoothstep(12.,200.,dist);
vec3 addColor=vec3(0.);
float snowFactor=top*top;
if(kind==1.||kind==10.){
  float mottling=grain.b*.47+coarse*.49+.1*grain.g;
  diffuseColor.rgb*=.48+.87*mottling;
  diffuseColor.rgb+=vec3(.002,.012,.001)*(grain.r*3.-1.);
  if (kind==1.) {
    diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.34,.21,.037)*(.56+grain.r),uAutumn*.71);
    float fleck=texture2D(uNoise,vec2(plan.x*.62,plan.y*.14)).g;
    diffuseColor.rgb*=1.+mist*(fleck-.5)*.76;
  }
} else if(kind==2.){
  diffuseColor.rgb*=.55+.66*grain.r+.91*(speck-.5);
  diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.38,.17,.027)*(.65+grain.b),uAutumn*.74);
} else if(kind==3.){
  vec2 coord=vec2(plan.x*.088,plan.y*.29);
  coord.y+=.087*texture2D(uNoise,coord*.46).r+.046*grain.b+.024*texture2D(uNoise,coord*6.).r;
  float n=texture2D(uNoise,coord).r;
  float vein=abs(sin(n*40.+coord.y*38.+3.3*grain.b));
  float r=texture2D(uNoise,vec2(plan.x*.019,plan.y*.187)).g;
  float ridge=texture2D(uNoise,coord*vec2(3.,7.)).b;
  diffuseColor.rgb*=.09+grain.b*.14+vein*.42+r*.27+speck*.49+ridge*.54;
  diffuseColor.rgb*=mix(.43,1.47,smoothstep(.27,.69,ridge*.68+grain.b*.32));
  diffuseColor.rgb+=vec3(.084,.078,.072)*smoothstep(.77,.94,vein*.45+grain.r*.56);
  diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.12,.071,.04),smoothstep(.84,.95,n+grain.g*.28)*.46);
  diffuseColor.rgb*=.64+.36*smoothstep(0.,1.1,p.y);
} else if(kind==4.||kind==14.){
  vec2 tile=plan*vec2(.92,1.55);
  tile.x+=.5*mod(floor(tile.y),2.);
  float seam=grout(tile,.86);
  diffuseColor.rgb*=.91+.12*grain.b+.053*grain.g-.28*mist*seam;
  diffuseColor.rgb*=1.-.15*(1.-smoothstep(.0,1.8,p.y));
  if(kind==4.)diffuseColor.rgb*=.98+.065*random2(floor(tile))*mist;
} else if(kind==5.){
  vec2 q=p.xz/vec2(1.22,.77);
  float edge=grout(q,.88);
  float tileTint=random2(floor(q));
  diffuseColor.rgb*=(.9+.13*tileTint-.34*edge)*mist+(1.-mist)*.968;
  diffuseColor.rgb*=.91+.13*grain.g+.063*coarse;
  snowFactor*=.61;
} else if(kind==6.){
  diffuseColor.rgb*=.66+.35*grain.g+.18*coarse+.16*speck;
  snowFactor*=.39;
} else if(kind==7.){
  diffuseColor.rgb*=.81+.31*grain.b-.24*mist*grout(plan*vec2(4.,1.7),.69);
} else if(kind==8.){
  vec2 windowXY=vec2(plan.x*.48,plan.y*.255);
  vec2 uv=fract(windowXY);
  float lampSeed=random2(floor(windowXY));
  float dark=smoothstep(.0,.095,uv.y)*(1.-smoothstep(.898,1.,uv.y));
  float frame=grout(windowXY,1.)*mist;
  diffuseColor.rgb*=(.63+.39*lampSeed+.17*dark)*(1.-.74*frame);
  float spec=pow(clamp(1.-abs(dot(ns,V)),0.,1.),3.);
  vec3 R=reflect(-V,ns);
  R.y+=.014*(lampSeed-.5);
  vec3 env=skyColor(R,1.);
  float skyline=.025+.069*texture2D(uNoise,vec2(R.x+R.z*.33,p.y*.001)).r;
  env=mix(vec3(.022,.045,.055)*(1.-.84*uNight),env,smoothstep(skyline-.041,skyline+.012,R.y+p.y*.009));
  addColor=env*(.119+.34*spec)*(.72+.44*lampSeed)*(1.-.85*frame);
  float room=smoothstep(.76-.15*uNight,.79-.15*uNight,lampSeed);
  lit=room*max(uDusk*.55,uNight)*dark*(1.-frame);
  addColor+=mix(vec3(.68,.36,.127),vec3(.98,.71,.32),lampSeed)*lit*(.4+uv.y*.54);
  snowFactor*=.1;
} else if(kind==9.){
  addColor=vec3(1.,.64,.26)*max(uNight*3.,uDusk*1.8);
} else if(kind==11.){
  vec3 R=reflect(-V,vec3(0.,1.,0.));
  float wave=texture2D(uNoise,p.xz*vec2(.045,.092)+vec2(uTime*.033,0.)).r;
  diffuseColor.rgb*=.63+.44*wave;
  addColor=skyColor(R,0.)*(.18+.32*pow(1.-abs(V.y),3.));
  snowFactor=0.;
} else if(kind==12.||kind==13.){
  diffuseColor.rgb*=vec3(1.16,.82,.89);
  addColor=vec3(.52,.029,.009)*max(uNight,uDusk*.3)*(kind==12.?1.:.32);
}
if(p.y<1.51){
   vec2 zone=(p.xz+vec2(1000.,840.))/1800.;
   vec3 field=texture2D(uGround,clamp(zone,vec2(.001),vec2(.999))).rgb;
   float blend=smoothstep(43.,131.,dist);
   ao=clamp(1.-field.r*.54-field.g*mix(.33,.59,max(blend,1.-uShadowLive))*(1.-uNight)*(1.-uSnow*.71),.35,1.);
   if(kind==11.||kind==3.||kind==12.)ao=1.;
   addColor+=vec3(.95,.55,.19)*field.b*max(uDusk*.39,uNight*.77);
}
if(uRain>.001 && top>.5){
  diffuseColor.rgb*=1.-uRain*.41;
  if(kind==5.||kind==6.)addColor+=skyColor(reflect(-V,ns),0.)*uRain*pow(1.-abs(V.y),2.)*smoothstep(.39,.82,coarse)*.54;
}
float cover=clamp((snowFactor*1.08+(grain.b-.5)*.36)*uSnow,0.,.97);
diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.891,.917,.97)*(.92+.11*grain.g),cover);
`
export function furnish(root,climate,ground,renderer,scene,compact){
 const shared={...climate.U,uGround:{value:ground},uShadowLive:{value:1}}
 const materials=[]
 let waterObj
 root.traverse(o=>{
  if(!o.isMesh)return
  const name=o.material.name
  const old=o.material
  const m=new T.MeshLambertMaterial({color:old.color,side:T.DoubleSide,name})
  m.shadowSide=T.DoubleSide
  m.customProgramCacheKey=()=> 'jxust-surfaces-v1'
  m.onBeforeCompile=shader=>{
    Object.assign(shader.uniforms,shared,{uKind:{value:table[name]||0}})
    shader.vertexShader='varying vec3 vWorld,vSurface;\n'+shader.vertexShader.replace('#include <project_vertex>',`
      #include <project_vertex>
      vWorld=(modelMatrix*vec4(transformed,1.)).xyz;
      vSurface=mat3(modelMatrix)*normal;
    `)
    shader.fragmentShader=header+shader.fragmentShader
      .replace('#include <color_fragment>','#include <color_fragment>\n'+coloring)
      .replace('#include <opaque_fragment>',`
        outgoingLight=outgoingLight*ao+addColor;
        #include <opaque_fragment>
      `)
  }
  materials.push(m)
  o.material=m;old.dispose()
  o.castShadow=!['grass','green','mow','lawn','path','paving','skyHill','hill','water','paint','asphalt','concrete','context','stripe'].includes(name)
  o.receiveShadow=!['skyHill','hill'].includes(name)
  if(name==='water')waterObj=o
 })
 scene.add(root)
 const mirror=waterObj&&lake(waterObj,scene,climate.U,compact)
 return {materials,update(camera,quality,frame,mode){
  shared.uShadowLive.value=renderer.shadowMap.enabled?1:0
  if(mirror){
    const {x,y,z}=camera.position
    const visible=quality>0&&y<57&&x<211&&x> -369&&z<277&&z> -632&&mode!=='panorama'
    mirror.visible=visible;waterObj.visible=!visible
    mirror.userData.refresh=frame%(compact?3:2)===0||!mirror.userData.once
  }
 }}
}
function lake(original,scene,U,compact){
 const geo=original.geometry.clone().translate(0,.68,0).rotateX(Math.PI/2)
 const mirror=new Reflector(geo,{textureWidth:compact?352:704,textureHeight:compact?240:448,multisample:0,clipBias:.005})
 mirror.position.y=-.68;mirror.rotation.x=-Math.PI/2
 const m=mirror.material
 Object.assign(m.uniforms,U)
 m.vertexShader='varying vec3 vSurfacePos;\n'+m.vertexShader.replace('void main() {','void main() { vSurfacePos=(modelMatrix*vec4(position,1.)).xyz;')
 m.fragmentShader=skyUniforms+`
 varying vec3 vSurfacePos;
 varying vec4 vUv;
 uniform sampler2D tDiffuse;
 #include <common>
 #include <logdepthbuf_pars_fragment>
 void main(){
   #include <logdepthbuf_fragment>
   vec3 v=normalize(cameraPosition-vSurfacePos);
   vec2 uv=vSurfacePos.xz;
   vec2 n=texture2D(uNoise,uv*.047+vec2(.017*uTime,.0)).rb;
   n+=texture2D(uNoise,uv*vec2(.037,.142)-vec2(.0,.024*uTime)).br*.43;
   n-=vec2(.74);
   vec2 q=vUv.xy/vUv.w+n*vec2(.019,.044)*(1.+uRain);
   vec3 image=texture2D(tDiffuse,clamp(q,vec2(.001),vec2(.999))).rgb;
   vec3 base=mix(vec3(.047,.163,.18),vec3(.022,.04,.083),uNight);
   float fresnel=pow(1.-clamp(v.y,.0,1.),3.);
   vec3 color=mix(base,image,.24+fresnel*.51);
   float s=max(dot(reflect(-v,normalize(vec3(n.x*.28,1.,n.y*.3))),uSun),.0);
   color+=pow(s,190.)*vec3(1.,.75,.41)*1.3;
   color+=uHorizon*.057;
   gl_FragColor=vec4(color,1.);
   #include <colorspace_fragment>
 }`
 const update=mirror.onBeforeRender
 mirror.onBeforeRender=(...args)=>{
   if(mirror.userData.refresh){
     skyFix(scene,true)
     update.call(mirror,...args)
     skyFix(scene,false)
     mirror.userData.once=true
   }
 }
 scene.add(mirror)
 return mirror
}
function skyFix(scene,on){
 for(const obj of scene.children)if(obj.userData.noReflection)obj.visible=!on
}
