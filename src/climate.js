import * as T from 'three'
import { smooth,clamp } from './routes.js'

export const presets={
 day:{name:'晴昼',dusk:0,night:0,snow:0,rain:0,spring:0,autumn:0},
 golden:{name:'秋阳',dusk:.34,night:0,snow:0,rain:0,spring:0,autumn:.83},
 afterglow:{name:'晚霞',dusk:.92,night:0,snow:0,rain:0,spring:0,autumn:0,vesper:1},
 dusk:{name:'黄昏',dusk:1,night:0,snow:0,rain:0,spring:0,autumn:.25},
 night:{name:'夜晚',dusk:0,night:1,snow:0,rain:0,spring:0,autumn:0},
 snow:{name:'落雪',dusk:0,night:.12,snow:1,rain:0,spring:0,autumn:0},
 rain:{name:'夏雨',dusk:0,night:.08,snow:0,rain:1,spring:0,autumn:0}
}
export const seasons=['春 · 花信','夏 · 骤雨','秋 · 暮色','冬 · 初雪']
export function seasonal(u){
 const band=(start,peak,fade,stop)=>smooth((u-start)/(peak-start))*(1-smooth((u-fade)/(stop-fade)))
 const thaw=smooth((u-.94)/.06)
 return {spring:1-smooth((u-.177)/.1)+thaw,rain:band(.26,.315,.388,.474)*.87,
   dusk:band(.445,.555,.665,.81),autumn:band(.425,.515,.67,.79),
   night:smooth((u-.696)/.19)*.73*(1-thaw),snow:smooth((u-.72)/.096)*(1-thaw)}
}
export function cinematic(u){
 return {...presets.day,dusk:smooth((u-.52)/.205)*(1-smooth((u-.762)/.213)),
   night:smooth((u-.77)/.214)*.89}
}
export const skyUniforms=`
uniform float uTime,uDusk,uNight,uSnow,uSpring,uAutumn,uRain;
uniform vec3 uZenith,uHorizon,uSun;
uniform sampler2D uNoise,uCumulus;
uniform float uVesper;
vec3 skyColor(vec3 d, float detailed) {
 float h=max(.0,d.y);
 float sd=max(.0,dot(d,uSun));
 vec3 color=mix(uHorizon,uZenith,1.-exp(-h*8.1));
 float amber=uAutumn*(1.-smoothstep(.35,.8,uDusk));
 color=mix(color,mix(uHorizon,uZenith,1.-exp(-h*2.2)),max(amber,max(uSnow,uNight)));
 float evening=uDusk*(1.-uNight)*(1.-uVesper);
 color=mix(color,mix(uHorizon,uZenith,1.-exp(-h*6.85)),evening);
 color+=vec3(1.,.52,.21)*evening*(.43*pow(sd,6.)+.55*pow(sd,36.));
 color+=vec3(1.,.94,.76)*(.21*pow(sd,16.)+.88*pow(sd,740.)+2.5*smoothstep(.99984,.99994,sd))*(1.-uRain*.9)*(1.-uNight)*(1.-evening*.91);
 if(d.y>-.03 && detailed>.5){
   // A smoothly tiled, ray-marched volume. Map channels are optical opacity
   // and multiple scattering, and slowly drift with the southern breeze.
   float phi=atan(d.x,-d.z);
   float altitude=asin(clamp(h,0.,.99999));
   vec2 co=vec2(.814+phi*.318309886+uTime*.00051,1.-altitude*1.455);
   vec2 density=texture2D(uCumulus,co).rg;
   float soft=texture2D(uNoise,co*vec2(1.55,2.7)+vec2(.031*uTime*.03,.0)).b;
   float opacity=density.x*smoothstep(.005,.081,h);
   float light=clamp(density.y/max(.051,density.x),0.,1.);
   vec3 sunlit=mix(vec3(.283,.35,.49),vec3(.926,.919,.986),smoothstep(.093,.984,light));
   sunlit+=.045*pow(sd,9.)+(.035*soft-.019);
   sunlit=mix(sunlit,vec3(.38,.26,.31)+vec3(.723,.341,.105)*light,evening*.89);
   sunlit=mix(sunlit,vec3(.126,.168,.199)+.32*light,uRain*.94);
   sunlit=mix(sunlit,vec3(.031,.046,.09)*(.36+.86*light),uNight);
   color=mix(color,sunlit,opacity*(1.-.72*evening)*(1.-1.111*amber)*(1.-uVesper*.914));
   vec2 high=d.xz/(.14+h)*.113+uTime*.00036;
   float haze=texture2D(uNoise,high).r;
   color=mix(color,mix(vec3(.56,.715,.81),vec3(.061,.089,.137),uNight),smoothstep(.58,.81,haze)*.137);
 }
 if(uVesper>.0){
   // Subtle horizontal high cloud at sunset, with the sun still above the ridge.
   vec2 w=vec2(atan(d.x,-d.z)*.31831+.634,h*3.41);
   float trail=texture2D(uNoise,w+uTime*.00064).r-.5;
   vec3 tint=mix(vec3(.742,.632,.548),vec3(.53,.571,.581),smoothstep(.01,.32,h));
   tint+=vec3(.17,.149,.139)*trail;
   tint+=vec3(1.,.53,.226)*(.043*pow(sd,18.)+.151*pow(sd,133.)+.312*pow(sd,508.));
   tint+=vec3(.87,.7,.48)*(smoothstep(.99968,.99994,sd)*.816+.315*pow(sd,2214.));
   color=mix(color,tint,uVesper*.984);
 }
 if(uNight>.04) {
   vec3 moon=normalize(vec3(-.34,.43,-.85));
   float l=max(0.,dot(d,moon));
   color+=vec3(.87,.88,.81)*uNight*(.16*pow(l,253.)+1.3*smoothstep(.99965,.99978,l));
   vec2 star=vec2(atan(d.x,d.z),asin(d.y)) * 153.;
   float rnd=fract(sin(dot(floor(star),vec2(14.5161,57.19)))*43758.54);
   color+=vec3(.82,.96,1.)*smoothstep(.997,1.,rnd)*(1.-smoothstep(.01,.135,length(fract(star)-.5)))*uNight*smoothstep(.0,.33,h);
 }
 return color;
}`
export function makeClimate(scene,renderer,noise,compact,cumulus) {
 const U={uCumulus:{value:cumulus},uNoise:{value:noise},uTime:{value:0},uZenith:{value:new T.Color()},uHorizon:{value:new T.Color()},uSun:{value:new T.Vector3()}}
 const keys=['vesper','night','dusk','spring','autumn','rain','snow']
 const state={vesper:0,...presets.day}
 const target={...state}
 for(const k of keys)U['u'+k[0].toUpperCase()+k.slice(1)]={value:state[k]}
 const sky=new T.Mesh(new T.SphereGeometry(3000,48,24),new T.ShaderMaterial({
   side:T.BackSide,depthWrite:false,depthTest:false,
   uniforms:U,
   vertexShader:`varying vec3 vSky;
   void main(){
    vSky=position;
    gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);
    gl_Position.z=gl_Position.w;
   }`,
   fragmentShader:skyUniforms+`
    varying vec3 vSky;
    void main(){
     gl_FragColor=vec4(skyColor(normalize(vSky),1.),1.);
     #include <colorspace_fragment>
    }`
 }))
 sky.renderOrder=-10000;sky.frustumCulled=false
 scene.add(sky)
 scene.fog=new T.FogExp2(0xaed8eb,.00107)
 const fill=new T.HemisphereLight(0xe0efff,0xe0bb93,1.68)
 const sun=new T.DirectionalLight(0xffefd3,2.14)
 scene.add(fill,sun,sun.target)
 sun.castShadow=true
 sun.shadow.mapSize.setScalar(compact?1024:2048)
 const lens=sun.shadow.camera
 Object.assign(lens,{top:106,bottom:-106,left:-106,right:106,near:2,far:495})
 lens.updateProjectionMatrix()
 sun.shadow.normalBias=.061;sun.shadow.bias=-.000194
 sun.shadow.radius=2.2
 const sColor=new T.Color()
 const anchor=new T.Vector3(1e5,0,0),lastSun=new T.Vector3()
 function update(dt,time,camera,reset=false) {
    const k=reset?1:1-Math.exp(-dt*4.2)
    for(const id of keys){
      state[id]+=((target[id]||0)-state[id])*k
      U['u'+id[0].toUpperCase()+id.slice(1)].value=state[id]
    }
    U.uTime.value=time
    const {dusk:D,night:N,snow:S,rain:R,vesper:V}=state
    const mix=(c,d,dusk,snow,rain,night)=>c.set(d).lerp(sColor.set(dusk),D).lerp(sColor.set(snow),S).lerp(sColor.set(rain),R).lerp(sColor.set(night),N)
    mix(U.uZenith.value,0x166bc1,0x253c6d,0xa4bed9,0x485f70,0x071430)
    mix(U.uHorizon.value,0xc3e6fa,0xf9ad8b,0xe3eef4,0xa9bfc6,0x273a60)
    const amber=state.autumn*(1.-smooth((D-.35)/.45))
    U.uHorizon.value.lerp(sColor.set(0xffead6),amber)
    U.uZenith.value.lerp(sColor.set(0x99c7e7),amber)
    U.uZenith.value.lerp(sColor.set(0x798798),V)
    U.uHorizon.value.lerp(sColor.set(0xc9b4a0),V)
    scene.fog.color.copy(U.uHorizon.value)
    // Aerial views rise above the ground mist. Retain seasonal contrast across the whole site.
    const air=smooth((camera.position.y-20)/300)
    scene.fog.density=(.00069+.00083*S+.00105*R-.00009*N-.00031*V)*(1-air*.704-.108*smooth((camera.position.y-490)/830))
    mix(fill.color,0xe0eeff,0xffdece,0xf0f7ff,0xc5def8,0x718ac3)
    mix(fill.groundColor,0xe7d2bd,0xf0a785,0xd3e6fb,0x9aacb2,0x666a9c)
    fill.intensity=1.55-.65*D+.29*S-.68*N-.16*R
    mix(sun.color,0xffefd3,0xff9754,0xfffaff,0xdde6ee,0x9fbfff)
    sun.intensity=(2.67-1.66*D)*(1-N*.78)*(1-.82*R)*(1-S*.62)
    sun.color.lerp(sColor.set(0xffd5a9),amber)
    sun.intensity+=.742*amber
    fill.intensity+=.366*amber
    fill.color.lerp(sColor.set(0xadbbcd),V)
    fill.groundColor.lerp(sColor.set(0x848997),V)
    fill.intensity*=1.-.33*V
    sun.intensity*=1.-.76*V
    const dir=U.uSun.value.set(-.64-.32*D,1.02-.967*D+.3*N-.57*amber,.619-.887*D-.58*N-.69*amber).normalize()
    if(V>0)dir.lerp(new T.Vector3(-.8791,.09905,-.46616),V).normalize()
    const here=camera.position
    if(anchor.distanceTo(here)>14||reset||dir.distanceTo(lastSun)>.032){
      anchor.copy(here)
      const ahead=camera.getWorldDirection(new T.Vector3())
      sun.target.position.set(here.x+ahead.x*54,4,here.z+ahead.z*54)
      sun.position.copy(sun.target.position).addScaledVector(dir,246)
      sun.target.updateMatrixWorld()
      renderer.shadowMap.needsUpdate=true
      lastSun.copy(dir)
    }
 }
 return {U,sun,state,target,update,set(s){Object.assign(target,{vesper:0},typeof s==='string'?presets[s]:s)}}
}
export function addParticles(scene,U,compact){
 const count=compact?1850:4800
 const geo=new T.BufferGeometry(),arr=new Float32Array(count*3)
 let seed=1958
 for(let i=0;i<arr.length;i++)arr[i]=((seed=Math.imul(seed,1664525)+1013904223)>>>0)/4294967296
 geo.setAttribute('position',new T.BufferAttribute(arr,3))
 const mat=new T.ShaderMaterial({
   uniforms:U,transparent:true,depthWrite:false,
   vertexShader:`
   #include <common>
   #include <logdepthbuf_pars_vertex>
   uniform float uTime,uSnow,uRain,uSpring,uAutumn;
   varying float opacityV;
   varying float offset;
   void main(){
     float rate=2.1+position.x*.68+uRain*14.;
     vec3 shift=vec3(uTime*(.77+uRain*1.27)+sin(position.x*58.+uTime),-uTime*rate,cos(position.z*50.+uTime*.92));
     vec3 span=vec3(45.,29.,45.);
     vec3 p=mod(position*span+shift-cameraPosition,span)+cameraPosition-span*.5;
     p.y+=5.;
     vec4 v=viewMatrix*vec4(p,1.);
     opacityV=(1.-smoothstep(12.,24.,length(v.xyz)))*smoothstep(.0,.44,p.y)*.89;
     offset=position.x;
     if(position.y>max(uRain,max(uSnow,.21*max(uSpring,uAutumn))))opacityV=0.;
     gl_PointSize=clamp((44.+position.z*34.)*(1.+uRain*2.8+max(uSpring,uAutumn))/-v.z,1.,18.);
     gl_Position=projectionMatrix*v;
     #include <logdepthbuf_vertex>
   }`,
   fragmentShader:`
   #include <common>
   #include <logdepthbuf_pars_fragment>
   uniform float uSnow,uRain,uSpring,uAutumn;
   varying float opacityV;
   varying float offset;
   void main(){
     #include <logdepthbuf_fragment>
     vec2 q=gl_PointCoord-.5;
     q.x=(q.x-q.y*.16*uRain)*(1.+uRain*8.);
     float a=(1.-smoothstep(.12,.49,length(q)))*opacityV;
     if(a<.008)discard;
     vec3 c=mix(vec3(.95,.98,1.),vec3(1.,.46,.62),uSpring);
     c=mix(c,vec3(1.,.23+offset*.31,.035),uAutumn);
     gl_FragColor=vec4(c,a*(1.-uRain*.64));
     #include <colorspace_fragment>
   }`
 })
 const flakes=new T.Points(geo,mat)
 flakes.frustumCulled=false;flakes.renderOrder=8;scene.add(flakes)
 return flakes
}
