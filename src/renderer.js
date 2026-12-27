import * as T from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { gunzipSync } from 'fflate'
import { makeClimate,addParticles } from './climate.js'
import { furnish } from './surfaces.js'
import { plantForest,plantBeds,lightPoints } from './forest.js'

const urls=window.CAMPUS.urls
async function unpack(){
 let input
 if(urls['east.bin'].startsWith('data:')){
   const text=atob(urls['east.bin'].split(',')[1])
   input=new Uint8Array(text.length)
   for(let i=0;i<text.length;i++)input[i]=text.charCodeAt(i)
 }else{
   const res=await fetch(urls['east.bin'])
   if(!res.ok)throw new Error('模型下载失败 '+res.status)
   input=new Uint8Array(await res.arrayBuffer())
 }
 const buffer=input[0]===31?gunzipSync(input):input
 return new GLTFLoader().parseAsync(buffer.buffer,'')
}
async function texture(name,repeat){
 const t=await new T.TextureLoader().loadAsync(urls[name]).catch(()=>{
    const fallback=new T.DataTexture(new Uint8Array(repeat?[128,125,128,255]:[0,0,0,255]),1,1)
    fallback.needsUpdate=true
    return fallback
 })
 if(repeat)t.wrapS=t.wrapT=T.RepeatWrapping
 t.flipY=false
 return t
}
export async function makeRenderer(site,progress){
 const canvas=document.querySelector('#world')
 const compact=matchMedia('(pointer:coarse)').matches||innerWidth<740
 let renderer
 try {
   renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false,logarithmicDepthBuffer:true,powerPreference:'high-performance'})
 } catch {
   throw new Error('需要支持 WebGL 2 的浏览器，请启用硬件加速后重试')
 }
 const scene=new T.Scene()
 const camera=new T.PerspectiveCamera(52,innerWidth/innerHeight,.075,4500)
 const opt={mode:'auto',tier:compact?1:2}
 renderer.outputColorSpace=T.SRGBColorSpace
 renderer.shadowMap.type=T.PCFSoftShadowMap
 renderer.shadowMap.autoUpdate=false
 function resize(){
   const ratios=compact?[.9,1.18,1.65]:[.84,1.1,1.68]
   const cap=compact?[480000,920000,1520000]:[890000,1580000,3280000]
   const dpr=Math.min(devicePixelRatio,ratios[opt.tier],Math.sqrt(cap[opt.tier]/(innerWidth*innerHeight)))
   renderer.setPixelRatio(Math.max(.52,dpr))
   renderer.setSize(innerWidth,innerHeight,false)
   camera.aspect=innerWidth/innerHeight
   camera.updateProjectionMatrix()
   renderer.shadowMap.enabled=opt.tier>0
   renderer.shadowMap.needsUpdate=true
 }
 resize()
 window.addEventListener('resize',resize)
 progress(23,'正在载入校园模型')
 const [{scene:root},ground,noise]=await Promise.all([unpack(),texture('ground.webp',false),texture('noise.png',true)])
 progress(61,'正在铺设道路与水岸')
 const weather=makeClimate(scene,renderer,noise,compact)
 const surfaces=furnish(root,weather,ground,renderer,scene,compact)
 await new Promise(requestAnimationFrame)
 const trees=plantForest(scene,site.trees,weather.U,compact)
 plantBeds(scene,site.cover,weather.U,compact)
 const flakes=addParticles(scene,weather.U,compact)
 const lamps=lightPoints(scene,site.lights,weather.U)
 progress(81,'正在准备光影与植被')
 let frames=0,seconds=0,total=0,fps=0,slow=0
 function render(dt,time,mode,force=false) {
    weather.update(dt,time,camera,force)
    flakes.visible=Math.max(weather.state.rain,weather.state.snow,weather.state.spring,weather.state.autumn)>.016
    lamps.visible=weather.state.night>.016||weather.state.dusk>.016
    surfaces.update(camera,opt.tier,total++,mode)
    renderer.render(scene,camera)
    frames++;seconds+=dt
    if(seconds>2.15){
       fps=frames/seconds
       if(opt.mode==='auto'&&fps<(compact?25:31)&&opt.tier>0){
          if(++slow>=2){opt.tier--;resize();slow=0}
       }else slow=0
       seconds=frames=0
    }
 }
 function quality(mode){
    opt.mode=mode;opt.tier=mode==='auto'?(compact?1:2):(mode==='high'?2:0)
    resize()
 }
 async function panorama(){
    // Export a genuine equirectangular 360° image from six 90° viewpoints.
    const width=compact?2048:4096,height=width/2
    const target=new T.WebGLCubeRenderTarget(width/4,{generateMipmaps:false,minFilter:T.LinearFilter})
    const cube=new T.CubeCamera(.09,4500,target)
    cube.position.copy(camera.position)
    cube.rotation.y=new T.Euler().setFromQuaternion(camera.quaternion,'YXZ').y
    const old=renderer.getRenderTarget()
    surfaces.update(camera,0,total,'panorama')
    cube.update(renderer,scene)
    const out=new T.WebGLRenderTarget(width,height,{depthBuffer:false})
    const flat=new T.Scene(),orth=new T.OrthographicCamera(-1,1,1,-1,0,1)
    const shader=new T.ShaderMaterial({
      uniforms:{mapCube:{value:target.texture}},
      vertexShader:'varying vec2 v; void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}',
      fragmentShader:`varying vec2 v;uniform samplerCube mapCube;
      void main(){float a=(v.x-.5)*6.28318530718;float b=(.5-v.y)*3.141592654;
      vec3 d=vec3(sin(a)*cos(b),sin(b),-cos(a)*cos(b));
      vec3 color=textureCube(mapCube,d).rgb;
      gl_FragColor=vec4(mix(12.92*color,1.055*pow(max(color,vec3(.0)),vec3(1./2.4))-.055,step(vec3(.0031308),color)),1.);}`
    })
    const plane=new T.PlaneGeometry(2,2)
    flat.add(new T.Mesh(plane,shader))
    renderer.setRenderTarget(out);renderer.render(flat,orth)
    const pixels=new Uint8Array(width*height*4)
    renderer.readRenderTargetPixels(out,0,0,width,height,pixels)
    renderer.setRenderTarget(old)
    const tmp=document.createElement('canvas')
    tmp.width=width;tmp.height=height
    tmp.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(pixels.buffer),width,height),0,0)
    target.dispose();out.dispose();plane.dispose();shader.dispose()
    return tmp
 }
 return {scene,renderer,camera,weather,render,quality,resize,compact,panorama,
   stats:()=>({fps,tier:opt.tier,frames:total,draws:renderer.info.render.calls,triangles:renderer.info.render.triangles,pixels:[canvas.width,canvas.height],trees:trees.length})}
}
