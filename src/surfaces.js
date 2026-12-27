import * as T from 'three'
import { Reflector } from 'three/examples/jsm/objects/Reflector.js'
import { skyUniforms } from './climate.js'

const table = {
 limestone:19,cement:19,graniteJet:20,blackWater:21,rib:22,ribShade:22,seal:13,verdigris:8,carmine:13,tileBlue:7,
 litSign:17,lantern:18,hill:15,skyHill:15,grass:1,green:16,lawn:1,marsh:1,hedge:2,shrub:2,bush:2,stone:3,sand:4,cream:4,mortar:4,brick:4,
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
if(kind==1.||kind==10.||kind==16.){
  float mottling=grain.b*.47+coarse*.49+.1*grain.g;
  diffuseColor.rgb*=.48+.87*mottling;
  diffuseColor.rgb+=vec3(.002,.012,.001)*(grain.r*3.-1.);
  if (kind==16.){
    float land=texture2D(uNoise,p.xz*.00162+vec2(.26,.19)).b;
    float scatter=texture2D(uNoise,p.xz*.0061).r;
    float blockHue=random2(floor((p.xz+vec2(7.,-2.))/vec2(68.,35.)));
    vec3 pasture=mix(vec3(.048,.16,.046),vec3(.297,.32,.146),land*.56+blockHue*.32+scatter*.13);
    diffuseColor.rgb=mix(diffuseColor.rgb,pasture,.49);
    diffuseColor.rgb*=.72+.52*scatter;
  }
  if (kind==1.) {
    diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.34,.21,.037)*(.56+grain.r),uAutumn*.71);
    float fleck=texture2D(uNoise,vec2(plan.x*.62,plan.y*.14)).g;
    vec2 a=p.xz*vec2(.231,.135);
    float fine=texture2D(uNoise,a*4.,-.86).g;
    float chalk=texture2D(uNoise,p.xz*.039+vec2(.31,.61)).b;
    float broken=texture2D(uNoise,plan*.56,-.56).r;
    float sway=clamp(.27+.31*broken+.67*chalk-.39*grain.r,.0,1.);
    vec3 meadow=mix(vec3(.053,.131,.012),vec3(.301,.337,.048),sway);
    float zone=smoothstep(83.,139.,p.x)*(1.-smoothstep(242.,278.,p.x))*smoothstep(-1.,41.,p.z)*(1.-smoothstep(143.,173.,p.z));
    diffuseColor.rgb=mix(diffuseColor.rgb,meadow,zone*(1.-uAutumn*.84)*.94);
    diffuseColor.rgb*=.934+.58*(grain.b-.5)+.32*(coarse-.5)+mist*(.57*(fleck-.5)+.86*(fine-.5)+.81*(broken-.5));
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
 } else if(kind==19.){
  vec2 q=plan/vec2(1.305,.846);
  float seam=grout(q,1.03)*(1.-smoothstep(184.,320.,dist));
  float tint=random2(floor(q));
  diffuseColor.rgb*=(.906+.105*tint+.12*(grain.g-.3)-.245*seam)*(.79+.21*smoothstep(.2,1.98,p.y));
  float edge=min(min(fract(q.x),1.-fract(q.x)),min(fract(q.y),1.-fract(q.y)));
  diffuseColor.rgb+=.03*mist*smoothstep(.01,.015,edge)*(1.-smoothstep(.015,.036,edge));
} else if(kind==20.||kind==21.){
  vec3 R=reflect(-V,ns);
  diffuseColor.rgb*=.59+speck*.67;
  float fresnel=pow(max(.0,1.-abs(dot(ns,V))),4.);
  addColor=skyColor(R,0.)*(.019+.113*fresnel);
  if(kind==21.){
    vec2 rel=p.xz-vec2(-4.77,227.17);
    float a=length(rel);
    // Reflect the four red posts and the elevated red lintels in the shallow pool.
    vec3 ray=normalize(R+vec3(.006*(grain.r-.5),0.,.007*(grain.b-.5)));
    vec2 hit=(sign(rel)*vec2(2.97)-rel)/vec2(abs(ray.x)<.001?.001:ray.x,abs(ray.z)<.001?.001:ray.z);
    vec2 z1=rel.yx+ray.zx*hit;
    vec2 hh=hit*ray.y+.24;
    for(int j=0;j<2;j++){
      float h=hh[j],z=abs(z1[j]);
      float bar=max(1.-smoothstep(.09,.23,abs(z-2.97)),max(1.-smoothstep(.1,.27,abs(h-10.37)),1.-smoothstep(.09,.26,abs(h-9.04))));
      float red=max(bar,1.-smoothstep(.13,.26,z));
      addColor=mix(addColor,vec3(.195,.007,.016)*(1.-uNight*.67),red*step(z,3.18)*step(.23,h)*step(h,10.72));
    }
    snowFactor=0.;
  }
} else if(kind==22.){
  float gleam=pow(max(.0,1.-abs(dot(ns,V))),3.);
  diffuseColor.rgb*=.87+.15*grain.r;
  addColor=skyColor(reflect(-V,ns),0.)*(.027+.082*gleam);
} else if(kind==5.){
  vec2 q=p.xz/vec2(.934,.633);
  float edge=grout(q,.88);
  float tileTint=random2(floor(q));
  diffuseColor.rgb*=(.9+.13*tileTint-.241*edge)*mist+(1.-mist)*.968;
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
  lit=room*max(uDusk*.24,uNight)*dark*(1.-frame);
  addColor+=mix(vec3(.68,.36,.127),vec3(.98,.71,.32),lampSeed)*lit*(.4+uv.y*.54);
  snowFactor*=.1;
  addColor*=1.-.84*uVesper;
  if(p.y>22.1&&p.y<=35.8&&max(abs(p.x),abs(p.z))<54.){
    float gleam=exp(-abs(p.y-28.64)*1.4);
    addColor=mix(addColor,addColor*.21+vec3(.14,.19,.19)*gleam,max(uNight,uDusk)*.91);
  }
} else if(kind==17.||kind==18.){
  addColor=vec3(.91,.91,.83)*max(uNight*1.69,uDusk*1.16)*(kind==17.?1.:.76);
} else if(kind==9.){
  addColor=vec3(1.,.785,.47)*max(uNight*3.,smoothstep(.51,.98,uDusk)*2.21);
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
   addColor+=vec3(.95,.55,.19)*field.b*max(uDusk*.28,uNight*.53)*(.31+.69*top)*(1.-smoothstep(.16,1.5,p.y));
}
if (kind==3. && abs(p.x)<8.54 && abs(p.z-400.)<3.) {
   float spot=exp(-.21*pow(length(vec2(mod(p.x+2.2,4.4)-2.2,p.y-.48)),2.));
   addColor+=vec3(.94,.71,.43)*spot*max(uNight*.21,uDusk*.11);
}
if (kind==13.&&max(abs(p.x),abs(p.z))<54.) {
   addColor*=.32;
   diffuseColor.rgb*=1.-max(uDusk,uNight)*.38;
}
// Architectural shadowing inside deep overhangs, also used when the sun's
// local shadow map does not reach the far shore. Fall-off is in site metres.
float reach=max(abs(p.x),abs(p.z));
if(reach<57.9){
  float u=abs(p.z)>abs(p.x)?p.x:p.z;
  float glow=max(uNight,smoothstep(.48,.97,uDusk));
  float lower=smoothstep(3.2,4.,p.y)*(1.-smoothstep(21.72,22.07,p.y));
  float occlusion=1.-smoothstep(40.,53.,reach);
  ao*=1.-occlusion*(lower*.61+.13);
  if(kind==8.&&lower>.0){
    addColor*=1.-occlusion*.76;
    diffuseColor.rgb*=.68;
  }
  if(p.y>21.7 && p.y<36.01 && reach>48.6){
    float v=abs(p.y-28.37);
    float line=exp(-v*6.42);
    float under=smoothstep(21.9,22.36,p.y)*(1.-smoothstep(34.67,35.6,p.y));
    if(kind==8.||kind==22.){
      ao*=1.-.51*glow;
      if(kind==22.)diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.086,.122,.123),glow);
      addColor*=mix(1.,.11,glow);
      float sparkle=random2(floor(vec2(u*.72,p.y*1.68)));
      addColor+=vec3(.51,.62,.594)*(line*.31+exp(-v*.67)*.026+step(.943,sparkle)*.062)*glow*under;
      if(kind==8.)addColor+=vec3(.029,.065,.086)*.38*under;
    }
  }
  if(lower>.01){
    float signFace=step(abs(u),19.35)*step(12.38,p.y)*step(47.22,reach);
    float distX=mod(u+4.225,8.45)-4.225;
    float pool=exp(-(distX*distX*.114+pow(abs(p.y-21.2)*.47,2.)));
    if(kind==13.)addColor=vec3(.126,.011,.018)*glow;
    vec3 warm=vec3(1.,.849,.631);
    float spot=exp(-.285*pow(abs(mod(u+4.0,8.)-4.),2.));
    float above=exp(-.91*abs(p.y-21.42));
    addColor+=warm*glow*(pool*.34*signFace+.092*above*spot+.036*above)*(1.-smoothstep(.11,.48,norm.y));
    if(abs(u)<7.65&&p.y<12.47&&reach>40.){
      float line=exp(-abs(p.y-10.6)*1.59);
      addColor+=vec3(.68,.82,.63)*glow*(line*.34+.11);
    }
    if(kind==14.)addColor+=vec3(.081,.099,.107)*glow*lower*(.52+.48*smoothstep(6.,15.,p.y));
    if(kind==8.&&reach>41.){
      addColor+=vec3(.004,.016,.021)*glow;
      float blind=smoothstep(.9,.999,random2(floor(vec2(u*.84,p.y*.27))));
      addColor+=vec3(.105,.124,.118)*glow*blind;
    }
  }
  if(kind==13.)diffuseColor.rgb*=vec3(.73,1.21,1.42);
}
if(uRain>.001 && top>.5){
  diffuseColor.rgb*=1.-uRain*.41;
  if(kind==5.||kind==6.)addColor+=skyColor(reflect(-V,ns),0.)*uRain*pow(max(.0,1.-abs(V.y)),2.)*smoothstep(.39,.82,coarse)*.54;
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
    Object.assign(shader.uniforms,shared,{uKind:{value:table[name]||0},uCloth:{value:({flagL:-1.98,flagR:1.98,flagC:0,flagStar:0})[name]??-99}})
    shader.vertexShader='varying vec3 vWorld,vSurface; uniform float uTime,uCloth;\n'+shader.vertexShader.replace('#include <project_vertex>',`
      if(uCloth>-4.){
        float s=max(0.,position.x-uCloth);
        float gust=sin(s*3.25-3.2*uTime+.39*position.y)+.41*sin(5.3*s+position.y*.13-4.7*uTime);
        transformed.z+=s*.063*gust;
        transformed.y+=s*.029*gust;
      }
      #include <project_vertex>
      vWorld=(modelMatrix*vec4(transformed,1.)).xyz;
      vSurface=mat3(modelMatrix)*normal;
    `)
    shader.fragmentShader=header+shader.fragmentShader
      .replace('#include <color_fragment>','#include <color_fragment>\n'+coloring)
      .replace('#include <fog_fragment>',`
        #include <fog_fragment>
        #ifdef USE_FOG
          // Haze builds up past the campus boundary. Hide the finite terrain rim.
          float horizonRadius=length((vWorld.xz+vec2(74.,115.))*vec2(.97,1.));
          float extraHaze=smoothstep(790.,1790.,horizonRadius)*smoothstep(140.,640.,dist);
          if(kind==15.)extraHaze=mix(mix(.43,.91,smoothstep(970.,2720.,dist)),extraHaze,smoothstep(106.,330.,cameraPosition.y));
          gl_FragColor.rgb=mix(gl_FragColor.rgb,fogColor,extraHaze);
        #endif
      `)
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
 return {materials,update(camera,quality,frame,mode,force=false){
  shared.uShadowLive.value=renderer.shadowMap.enabled?1:0
  if(mirror){
    const {x,y,z}=camera.position
    const visible=quality>0&&y<57&&x<211&&x> -369&&z<277&&z> -632&&mode!=='panorama'
    mirror.visible=visible;waterObj.visible=!visible
    mirror.userData.refresh=force||frame%(compact?3:2)===0||!mirror.userData.once
  }
 }}
}
function lake(original,scene,U,compact){
 const geo=original.geometry.clone().translate(0,.68,0).rotateX(Math.PI/2)
 const mirror=new Reflector(geo,{textureWidth:compact?384:1024,textureHeight:compact?248:576,multisample:0,clipBias:.005})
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
   vec2 detail=texture2D(uNoise,uv*vec2(.93,1.64)+vec2(.091,-.137)*uTime).gb-.5;
   float ripple=sin(uv.x*16.+uv.y*43.+n.r*12.+uTime*3.)*(1.-uVesper*.75)+detail.y;
   vec2 wobble=(n*vec2(.013,.032)+detail*vec2(.001,.002))*(1.+uRain-.47*uDusk);
   vec2 slant=vec2(uv.x*.675-uv.y*.738,uv.x*.738+uv.y*.675);
   vec2 lines=texture2D(uNoise,slant*vec2(.017,.322)+vec2(.009,uTime*.055)).rb-.47;
   vec2 fine=texture2D(uNoise,slant*vec2(.086,.37)-vec2(0.,uTime*.072),-1.0).gb-.5;
   float riffle=lines.x*1.45+lines.y*.55+fine.y*.83+fine.x*.27;
   vec2 vertical=vec2(n.x*.0031+.0023*lines.y+.0006*ripple,riffle*.074+.006*ripple);
   wobble=mix(wobble,vertical,uVesper);
   vec2 q=vUv.xy/vUv.w+wobble;
   vec3 image=texture2D(tDiffuse,clamp(q,vec2(.001),vec2(.999))).rgb;
   vec3 base=mix(mix(vec3(.039,.129,.137),vec3(.031,.027,.037),uDusk),vec3(.013,.018,.041),uNight);
   float fresnel=pow(1.-clamp(v.y,.0,1.),3.);
   vec3 color=mix(base,image,.24+fresnel*.51+.15*uDusk);
   if(uVesper>.01){
     vec3 streak=vec3(0.);
     for(int i=-2;i<=2;i++){
        vec2 at=vec2(q.x+float(i)*.00079,q.y+float(i)*(.055+.016*lines.x));
        streak+=texture2D(tDiffuse,clamp(at,vec2(.001),vec2(.999))).rgb;
     }
     vec3 waterColor=vec3(.0019,.0067,.0096)+mix(image,streak*.2,.68)*vec3(.774,.761,.744);
     float sunPath=pow(max(0.,dot(normalize(-v.xz),normalize(uSun.xz))),160.);
     waterColor+=vec3(.397,.191,.106)*sunPath;
     waterColor*=.89+.16*fine.x+.089*ripple+.095*riffle;
     color=mix(color,waterColor,uVesper);
   }
   float s=max(dot(reflect(-v,normalize(vec3(n.x*.28,1.,n.y*.3))),uSun),.0);
   color+=pow(s,190.)*vec3(1.,.75,.41)*1.3*(1.-.93*uDusk)*(1.-uNight);
   color+=uHorizon*.033*(1.-uDusk);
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
