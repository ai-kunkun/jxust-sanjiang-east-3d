import * as T from 'three'
import { smooth,clamp } from './routes.js'

export const presets={
 day:{name:'晴昼',dusk:0,night:0,snow:0,rain:0,spring:0,autumn:0},
 dusk:{name:'黄昏',dusk:1,night:0,snow:0,rain:0,spring:0,autumn:.25},
 night:{name:'夜晚',dusk:0,night:1,snow:0,rain:0,spring:0,autumn:0},
 snow:{name:'落雪',dusk:0,night:.12,snow:1,rain:0,spring:0,autumn:0},
 rain:{name:'夏雨',dusk:0,night:.08,snow:0,rain:1,spring:0,autumn:0}
}
export const seasons=['春 · 花信','夏 · 骤雨','秋 · 暮色','冬 · 初雪']
export function seasonal(u){
 const band=(start,peak,fade,stop)=>smooth((u-start)/(peak-start))*(1-smooth((u-fade)/(stop-fade)))
 return {spring:1-smooth((u-.177)/.1),rain:band(.26,.315,.388,.474)*.87,
   dusk:band(.445,.555,.665,.81),autumn:band(.425,.515,.67,.79),
   night:smooth((u-.696)/.19)*.73,snow:smooth((u-.72)/.096)}
}
export function cinematic(u){
 return {...presets.day,dusk:smooth((u-.52)/.205)*(1-smooth((u-.762)/.213)),
   night:smooth((u-.77)/.214)*.89}
}
export const skyUniforms=`
uniform float uTime,uDusk,uNight,uSnow,uSpring,uAutumn,uRain;
uniform vec3 uZenith,uHorizon,uSun;
uniform sampler2D uNoise;
vec3 skyColor(vec3 d, float detailed) {
 float h=max(.0,d.y);
 float sd=max(.0,dot(d,uSun));
 vec3 color=mix(uHorizon,uZenith,pow(clamp(h*1.17,.0,1.),.49));
 float evening=uDusk*(1.-uNight);
 color+=vec3(1.,.48,.19)*evening*(.34*pow(sd,6.)+.62*pow(sd,44.));
 color+=vec3(1.,.94,.76)*(.21*pow(sd,16.)+.88*pow(sd,740.)+2.5*smoothstep(.99984,.99994,sd))*(1.-uRain*.9)*(1.-uNight);
 if (d.y>-.05 && detailed>.5){
   vec2 co=d.xz/(max(.01,h)+.044)*.145+vec2(uTime*.0015,.12);
   float n=texture2D(uNoise,co).r*.68+texture2D(uNoise,co*2.64+vec2(.17,.01)).b*.24+texture2D(uNoise,co*8.).r*.08;
   n+=.072*(texture2D(uNoise,co*15.+uTime*.0015).b-.5);
   float cloud=smoothstep(.531-.122*uRain-.057*uSnow,.68-.092*uRain-.064*uSnow,n);
   float density=n-.21*texture2D(uNoise,co*1.174+.006).b;
   vec3 clouds=mix(vec3(.48,.58,.68),vec3(1.11,1.075,1.035),smoothstep(.375,.645,density));
   clouds=mix(clouds,vec3(1.,.5,.262),evening*.83);
   clouds=mix(clouds,vec3(.31,.40,.47),uRain*.9);
   clouds=mix(clouds,vec3(.073,.099,.148),uNight);
   color=mix(color,clouds,cloud*smoothstep(.016,.126,h)*.94);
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
export function makeClimate(scene,renderer,noise,compact) {
 const U={uNoise:{value:noise},uTime:{value:0},uZenith:{value:new T.Color()},uHorizon:{value:new T.Color()},uSun:{value:new T.Vector3()}}
 const keys=['night','dusk','spring','autumn','rain','snow']
 const state={...presets.day}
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
    const {dusk:D,night:N,snow:S,rain:R}=state
    const mix=(c,d,dusk,snow,rain,night)=>c.set(d).lerp(sColor.set(dusk),D).lerp(sColor.set(snow),S).lerp(sColor.set(rain),R).lerp(sColor.set(night),N)
    mix(U.uZenith.value,0x186ec0,0x445f92,0xa4bed9,0x485f70,0x071430)
    mix(U.uHorizon.value,0xc3e6fa,0xffba82,0xe3eef4,0xa9bfc6,0x273a60)
    scene.fog.color.copy(U.uHorizon.value)
    // Aerial views rise above the ground mist. Retain seasonal contrast across the whole site.
    const air=smooth((camera.position.y-20)/300)
    scene.fog.density=(.00073+.00083*S+.00105*R-.00009*N)*(1-air*.642)
    mix(fill.color,0xe0eeff,0xffdece,0xf0f7ff,0xc5def8,0x718ac3)
    mix(fill.groundColor,0xe7d2bd,0xf0a785,0xd3e6fb,0x9aacb2,0x666a9c)
    fill.intensity=1.55-.26*D+.29*S-.68*N-.16*R
    mix(sun.color,0xffefd3,0xff9754,0xfffaff,0xdde6ee,0x9fbfff)
    sun.intensity=(2.67+.20*D)*(1-N*.78)*(1-.82*R)*(1-S*.62)
    const dir=U.uSun.value.set(-.64+.2*D,1.02-.887*D+.3*N,.619-1.43*D-.58*N).normalize()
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
 return {U,sun,state,target,update,set(s){Object.assign(target,typeof s==='string'?presets[s]:s)}}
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
