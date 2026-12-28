import * as T from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import {finish} from './finish.js'
import {readNursery,plantNursery} from './nursery.js'
import { atelier } from './atelier.js'
import { unpackModel } from './unpack.js'
import { makeClimate,addParticles } from './climate.js'
import { lawn } from './meadow.js'
import { furnish } from './surfaces.js'
import { readPlants,plantSpecimens } from './specimens.js'
import { plantForest,plantBeds,lightPoints } from './forest.js'

const urls=window.CAMPUS.urls
async function unpack(progress){
 const detail=window.CAMPUS.detail
 const url=urls[detail?'atelier.bin':'east.bin']
 let input
 if(url.startsWith('data:')){
   const text=atob(url.split(',')[1])
   input=new Uint8Array(text.length)
   for(let i=0;i<text.length;i++)input[i]=text.charCodeAt(i)
 }else{
   const res=await fetch(url)
   if(!res.ok)throw new Error('模型下载失败 '+res.status)
   const total=Number(res.headers.get('content-length'))
   if(total>0&&res.body?.getReader&&!res.headers.get('content-encoding')){
     const reader=res.body.getReader()
     input=new Uint8Array(total)
     let offset=0
     while(true){
       const {done,value}=await reader.read()
       if(done)break
       input.set(value,offset);offset+=value.length
       progress(23+28*(offset/total),'载入校园模型 · '+Math.round(100*offset/total)+'%')
     }
     if(offset!==total)throw Error('模型传输中断')
   }else input=new Uint8Array(await res.arrayBuffer())
 }
 progress(54,'正在展开场景网格')
 if(detail)return atelier(input,progress)
 const buffer=unpackModel(input)
 return new GLTFLoader().parseAsync(buffer.buffer,'')
}
async function texture(name,repeat){
 const t=await new T.TextureLoader().loadAsync(urls[name]).catch(()=>{
    const fallback=new T.DataTexture(new Uint8Array(repeat?[128,125,128,255]:[0,0,0,255]),1,1)
    fallback.needsUpdate=true
    return fallback
 })
 if(repeat&&!t.isDataTexture){
   // Expand the single-channel noise into three tileable sampling patterns.
   const canvas=document.createElement('canvas')
   canvas.width=canvas.height=512
   const ctx=canvas.getContext('2d')
   ctx.imageSmoothingQuality='high';ctx.drawImage(t.image,0,0,512,512)
   const pixels=ctx.getImageData(0,0,512,512)
   let state=239
   for(let x=0;x<512;x++)for(let y=0;y<512;y++){
      const offset=(y*512+x)*4
      pixels.data[offset+1]=((state=Math.imul(state,1664525)+1013904223)>>>24)
      pixels.data[offset+2]=pixels.data[(x*512+((y-38)&511))*4]
   }
   ctx.putImageData(pixels,0,0)
   t.image=canvas;t.needsUpdate=true
 }
 if(repeat)t.wrapS=t.wrapT=T.RepeatWrapping
 t.flipY=false
 return t
}
export async function makeRenderer(site,progress){
 const canvas=document.querySelector('#world')
 const compact=matchMedia('(pointer:coarse)').matches||innerWidth<740
 let renderer
 try {
   renderer=new T.WebGLRenderer({canvas,antialias:true,alpha:false,powerPreference:'high-performance'})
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
 const [model,ground,noise,plants,cumulus,aggregate,stone]=await Promise.all([unpack(progress),texture(window.CAMPUS.detail?'shade.webp':'ground.webp',false),texture('noise.png',true),window.CAMPUS.detail?readNursery(urls):readPlants(urls['plants.bin']),texture('cumulus.webp',false),window.CAMPUS.detail&&texture('materials.webp',false),window.CAMPUS.detail&&texture('inscription.webp',false)])
 const {scene:root,meta}=model
 if(meta){site.trees=meta.trees;site.cover=meta.cover}
 progress(61,'正在铺设道路与水岸')
 cumulus.wrapS=T.RepeatWrapping
 const weather=makeClimate(scene,renderer,noise,compact,cumulus)
 if(aggregate){aggregate.anisotropy=4;stone.anisotropy=4;stone.colorSpace=T.SRGBColorSpace}
 const polish=finish(renderer,weather)
 const postAllowed=!compact&&!new URLSearchParams(location.search).has('flat')&&renderer.capabilities.maxSamples>=2
 let actual={calls:0,triangles:0}
 const surfaces=furnish(root,weather,ground,renderer,scene,compact,aggregate,stone)
 await new Promise(requestAnimationFrame)
 const trees=meta?[]:plantForest(scene,site.trees.filter(p=>p[3]!==2&&p[3]<4),weather.U,compact)
 const specimens=meta?plantNursery(scene,site.trees,plants,weather.U,compact):plantSpecimens(scene,site.trees,plants,weather.U,compact)
 const beds=plantBeds(scene,site.cover,weather.U,compact)
 const meadow=meta?()=>{}:lawn(scene,weather.U,compact)
 const flakes=addParticles(scene,weather.U,compact)
 const lamps=lightPoints(scene,site.lights,weather.U,site.lanterns,model.lights)
 progress(81,'正在准备光影与植被')
 let frames=0,seconds=0,total=0,fps=0,slow=0
 const previousView=new T.Matrix4(),previousProjection=new T.Matrix4()
 let previousTier=-1
 function select(force=false){
    camera.updateMatrixWorld()
    if(!force&&previousTier===opt.tier&&previousView.equals(camera.matrixWorld)&&previousProjection.equals(camera.projectionMatrix))return
    previousTier=opt.tier
    previousView.copy(camera.matrixWorld)
    previousProjection.copy(camera.projectionMatrix)
    model.select?.(camera,opt.tier)
    specimens.select(camera,false,opt.tier)
    beds(camera)
    meadow(camera,opt.tier)
 }
 function render(dt,time,mode,force=false) {
    // At survey altitude, a pedestrian near clip quantizes the depth of
    // neighbouring lawns and pavements into the same value. Move it out only
    // above the rooftops, preserving the foreground car on both rail routes.
    const near=mode==='ride'?.14:.245+Math.min(33,Math.max(0,camera.position.y-75)*.018)
    if(Math.abs(camera.near-near)>.00001){
       camera.near=near
       camera.updateProjectionMatrix()
    }
    weather.update(dt,time,camera,force)
    flakes.visible=Math.max(weather.state.rain,weather.state.snow,weather.state.spring,mode==='ride'?weather.state.autumn:0)>.016
    lamps.visible=weather.state.night>.016||weather.state.dusk>.016
    select(force)
    surfaces.update(camera,opt.tier,total++,mode,force)
    if(postAllowed&&opt.tier===2&&mode!=='panorama')actual=polish.render(scene,camera)
    else {
       polish.release();renderer.render(scene,camera)
       actual=renderer.info.render
    }
    frames++;seconds+=dt
    if(seconds>(opt.tier===2?1.72:2.15)){
       fps=frames/seconds
       const target=opt.tier===2?30:compact?23:26
       if(opt.mode==='auto'&&fps<target&&opt.tier>0){
          // Avoid changing the shader set over a single cold-start spike.
          if(++slow>=2||fps<18){opt.tier--;resize();slow=0}
       }else slow=0
       seconds=frames=0
    }
 }
 function quality(mode){
    frames=seconds=slow=0
    opt.mode=mode;opt.tier=mode==='auto'?(compact?1:2):(mode==='high'?2:0)
    resize()
 }
 async function panorama(){
    // Export a genuine equirectangular 360° image from six 90° viewpoints.
    const width=compact?2048:4096,height=width/2
    const target=new T.WebGLCubeRenderTarget(width/4,{generateMipmaps:false,minFilter:T.LinearFilter})
    const cube=new T.CubeCamera(Math.max(.19,camera.near),4500,target)
    cube.position.copy(camera.position)
    cube.rotation.y=new T.Euler().setFromQuaternion(camera.quaternion,'YXZ').y
    const old=renderer.getRenderTarget()
    surfaces.update(camera,opt.tier,total,'cube',true)
    model.select?.(camera,opt.tier,true)
    specimens.select(camera,true,opt.tier)
    beds(camera,true)
    let release
    try{
       release=surfaces.reflection(camera)
       cube.update(renderer,scene)
    }catch(error){
       target.dispose()
       throw error
    }finally{
       renderer.setRenderTarget(old)
       release?.()
       surfaces.update(camera,opt.tier,total,'panorama',true)
       select(true)
    }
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
    try{
       renderer.setRenderTarget(out)
       renderer.render(flat,orth)
       renderer.setRenderTarget(old)
       const pixels=new Uint8Array(width*height*4)
       // A synchronous 32 MiB GPU readback can freeze input during a download.
       await renderer.readRenderTargetPixelsAsync(out,0,0,width,height,pixels)
       const tmp=document.createElement('canvas')
       tmp.width=width;tmp.height=height
       tmp.getContext('2d').putImageData(new ImageData(new Uint8ClampedArray(pixels.buffer),width,height),0,0)
       return tmp
    }finally{
       renderer.setRenderTarget(old)
       target.dispose();out.dispose();plane.dispose();shader.dispose()
    }
 }
 return {scene,renderer,camera,weather,render,quality,resize,compact,panorama,meta,
   stats:()=>({fps,tier:opt.tier,frames:total,draws:actual.calls,triangles:actual.triangles,pixels:[canvas.width,canvas.height],trees:site.trees.length,treeBatches:trees.length+specimens.count})}
}
