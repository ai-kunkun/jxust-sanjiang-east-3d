import * as T from 'three'
import { enableOffline } from './cache.js'
import site from '../data/world.json'
import mainPlaces from '../data/places.json'
import routes from '../data/routes.json'
import cameras from '../data/cameras.json'
import alignment from '../data/alignment.json'
import { icons,icon,setIcon } from './icons.js'
import { vantagePoints,originalFlight } from './atelier.js'
import { survey } from './survey.js'
import { worldPhysics } from './navigation.js'
import { makeRenderer } from './renderer.js'
import { makeFlight,makeTrack,addTrack,clamp,smooth } from './routes.js'
import { presets,seasons,seasonal,cinematic } from './climate.js'
import { setupMap } from './map.js'

const places=[...mainPlaces,...site.markers.sort((a,b)=>a.id.localeCompare(b.id,'en',{numeric:true}))]
const $=s=>document.getElementById(s)
const all=s=>[...document.querySelectorAll(s)]
const canvas=$('world')
const params=new URLSearchParams(location.search)
const lerp=T.MathUtils.lerp
const pi=Math.PI
const progress=(p,text)=>{$('status').textContent=text;$('progress').style.width=p+'%'}
let toast
function tell(msg,time=2250){
 clearTimeout(toast)
 $('notification').textContent=msg
 $('notification').classList.add('live')
 toast=setTimeout(()=>$('notification').classList.remove('live'),time)
}
function fail(error){
 console.error(error)
 $('load').hidden=false
 $('load').classList.remove('ready')
 progress(100,'未能进入校园 · '+error.message)
 $('retry').hidden=false
 $('galleryFallback').hidden=false
 $('filmFallback').hidden=false
}
const asTime=n=>String(Math.floor(n/60)).padStart(2,'0')+':'+String(Math.floor(n%60)).padStart(2,'0')
function save(blob,name){
 if(!blob){tell('浏览器暂时无法保存图片');return}
 const url=URL.createObjectURL(blob),a=document.createElement('a')
 a.href=url;a.download=name;document.body.append(a);a.click();a.remove()
 setTimeout(()=>URL.revokeObjectURL(url),20000)
}
const modeNames={walk:'步行',fly:'自由飞行',flight:'自动航拍',ride:'四季过山车',panorama:'360° 全景'}
const weatherIcons={day:'sun',golden:'dusk',afterglow:'dusk',dusk:'dusk',night:'moon',snow:'snow',rain:'rain'}
const unitY=new T.Vector3(0,1,0)

async function start(){
 icons()
 progress(12,'正在校对地标和路线')
 const engine=await makeRenderer(site,progress)
 const {meta}=engine
 if(meta){
    // Keep the photographic comparison stops separate from standing on paths.
    // The V08 arch, sculpture and waterfront sit at different map coordinates.
    const refined={
      bridge:{p:[-113,1.92,119.5],at:[-98,119.5],target:[-88,4.3,119.5]},
      square:{p:[0,2.1,266],at:[0,228],target:[0,8.85,228]},
      library:{p:[.5,2.075,105],target:[0,17.43,36]},
      lake:{p:[127,1.975,154],target:[-32,12,10]},
      ...alignment,
      gate:{p:[.2,2.06,440],target:[.2,10,344],weather:'day'},
    }
    for(const spot of places)if(refined[spot.id])Object.assign(spot,refined[spot.id])
    places.unshift(...vantagePoints(meta))
    $('home').title='回到图书馆湖畔'
    $('home').setAttribute('aria-label',$('home').title)
 }
 const physics=meta?await survey(window.CAMPUS.urls['survey.bin']):worldPhysics(site)
 const {scene,camera,weather}=engine
 const keys=new Set(),fingers=new Map()
 const joy={x:0,z:0}
 let mode='walk',previous='walk',baseFov=50,frameAspect=0,roll=0,yaw=0,pitch=0,baseWeather='day'
 let lookX=0,lookY=0,bob=0,distance=0,time=0,frame=0,paused=false,rideDirection=1,tail=false,speed=1
 let id='gate',lineId='main',rig=null,ride=null,clock=0,clip=null,panoSpin=true,entryHeight=false
 let busy=false,first=true,map,lastSpot=-1,autoFrame=null,uiMuted=false,lastInput=0
 const tracks=new Map(),flight=meta?originalFlight(meta):makeFlight(routes.flight)
 const angles=new T.Euler(0,0,0,'YXZ')
 const music=new Audio()
 music.loop=true;music.volume=.48;music.preload='none'
 const playerMode=()=>mode==='ride'||mode==='flight'
 const dialog=()=>document.querySelector('dialog[open]')
 function clear(){
   keys.clear();fingers.clear();joy.x=joy.z=0
   $('joy').firstElementChild.style.transform=''
   bob=0
 }
 let listening=false
 function audioUI(){
    setIcon($('sound').firstElementChild,listening?'sound':'mute')
    const text=listening?'关闭音乐':'开启音乐'
    $('sound').title=text;$('sound').setAttribute('aria-label',text)
    $('sound').setAttribute('aria-pressed',String(listening))
 }
 function alignMusic(force=false){
    if(!playerMode()||!listening||!music.readyState)return
    const elapsed=clock*(mode==='flight'?flight.seconds:ride.seconds)
    const offset=elapsed%Math.max(.01,music.duration||120)
    if(force||(rideDirection===1&&Math.abs(music.currentTime-offset)>.56))music.currentTime=offset
 }
 function syncMusic(seek=false){
    if(!listening)return
    if(seek)alignMusic(true)
    if(document.hidden||dialog()||(playerMode()&&paused)){
       if(!music.paused)music.pause()
       return
    }
    music.playbackRate=playerMode()?speed:1
    if(music.paused)music.play().catch(e=>{
       if(e.name==='AbortError'||!listening)return
       listening=false;audioUI();tell('当前无法加载音乐，已保留漫游')
    })
 }
 music.addEventListener('loadedmetadata',()=>alignMusic(true))
 function sound(){
   listening=!listening;audioUI()
   if(!listening){music.pause();tell('音乐已暂停');return}
   if(!music.src)music.src=window.CAMPUS.urls['four-seasons.mp3']
   syncMusic(true)
   tell(playerMode()&&paused?'音乐已开启，继续播放时响起':'正在播放《三江四时》')
 }
 function fit(){
   const f=2*Math.atan(Math.tan(T.MathUtils.degToRad(baseFov)/2)*(frameAspect?clamp(frameAspect/camera.aspect,1,3.38):clamp(1.75/camera.aspect,.78,1.98)))
   const next=clamp(T.MathUtils.radToDeg(f),22,99)
   if(Math.abs(camera.fov-next)>.01){camera.fov=next;camera.updateProjectionMatrix()}
 }
 function perspective(p){
    camera.position.fromArray(p.p)
    const v=new T.Vector3().fromArray(p.target).sub(camera.position).normalize()
    yaw=Math.atan2(v.x,-v.z);pitch=Math.asin(v.y);baseFov=p.fov
    roll=p.roll||0;frameAspect=p.frameAspect||(p.ratio?p.ratio[0]/p.ratio[1]:0)
    camera.up.copy(unitY);camera.rotation.set(pitch,-yaw,roll,'YXZ')
    fit()
 }
 function freeLook(){
   camera.up.copy(unitY)
   angles.setFromQuaternion(camera.quaternion,'YXZ')
   pitch=clamp(angles.x,-1.49,1.49);yaw=-angles.y
   camera.rotation.set(pitch,-yaw,roll,'YXZ')
 }
 function closeWeather(){
   $('skyPanel').hidden=true
   $('weather').setAttribute('aria-expanded','false')
 }
 let weatherKey
 function weatherUI(key){
   if(weatherKey===key)return
   weatherKey=key
   setIcon($('weather').firstElementChild,weatherIcons[key])
   $('weather').querySelector('span').textContent=presets[key].name
   for (const b of all('[data-sky]'))b.setAttribute('aria-pressed',b.dataset.sky===key?'true':'false')
 }
 // Direct camera matches where available. For the schematic map, open a
 // related view of the neighbourhood, without preloading the exhibition.
 const nearbyPhoto={
   sunset:'sunset',lawn:'lawn',plaza:'plaza',gate:'A05',square:'D01',gallery:'D03',library:'A03',
   bridge:'E08',lake:'A01',wenshan:'C04',yuedao:'C05',hall:'E11',gym:'A08',track:'B04',
   pool:'B03',dushi:'C10',east:'B06',zhengmao:'C06',dining:'C08',jiuzhang:'E11',park:'E02',
   north:'E05',goddess:'D11',arts:'E05',exchange:'E02',zhihui:'E11',houde:'E11',fenghua:'C16',
   labs:'E10',minnong:'C16',executive:'A11',lianxi:'C03',sanshi:'C02',lixing:'C10',mingli:'E11',
   jingshi:'E11',meiyuan:'E02',zhiyuan:'E11',hospital:'C09',air:'A12',drone:'E14',roof:'A14'
 }
 function galleryURL(){
    const key=nearbyPhoto[id]||nearbyPhoto[id.split('-')[0]]||id
    const light=({afterglow:'dusk',golden:'dusk',rain:'day'})[baseWeather]||baseWeather
    const hash=['sunset','lawn','plaza'].includes(key)?key:key+'/'+light
    for(const link of all('[data-gallery]'))link.hash=hash
 }
 function chooseWeather(key,instant=false){
   if(!Object.hasOwn(presets,key))return
   baseWeather=key;weather.set(key);weatherUI(key);closeWeather();galleryURL()
   if(instant)weather.update(0,time,camera,true)
 }
 for(const key in presets){
   const b=document.createElement('button');b.dataset.sky=key
   b.innerHTML=icon(weatherIcons[key])+presets[key].name+(key==='snow'?'<b>模拟</b>':'')+icon('check')
   b.onclick=()=>chooseWeather(key);$('skyPanel').append(b)
 }
 const getRide=key=>{
    if(!tracks.has(key))tracks.set(key,makeTrack(routes[key],physics))
    return tracks.get(key)
 }
 function setupLine(key){
    const changed=key!==lineId
    lineId=key;ride=getRide(lineId)
    if(changed&&rig){rig.dispose();rig=null}
    if(!rig)rig=addTrack(ride,physics,scene,engine.compact)
    rig.group.visible=true;rig.update(clock,rideDirection)
    map.setLine(ride.plot,true,key)
 }
 function nameSpot(p){
    id=p.id;lastSpot=places.indexOf(p)
    galleryURL()
    $('placeName').textContent=p.name
    $('placeLabel').textContent=p.v08?'精细版 · '+p.id:'当前地标'
    $('place').title=p.description+' · 打开地图'
 }
 function setUrl(target,clearTime=false){
    if(window.CAMPUS.offline)return
    try{
      const url=new URL(location.href)
      if(clearTime||url.hash!=='#'+target)url.searchParams.delete('t')
      if(target==='ride'){
        if(lineId==='lake')url.searchParams.set('line','lake')
        else url.searchParams.delete('line')
      }
      url.hash=target
      history.replaceState(null,'',url)
    }catch{}
 }
 function playUI(){
    syncMusic()
    const button=$('pause')
    setIcon(button.firstElementChild,paused?'play':'pause')
    button.setAttribute('aria-label',paused?'继续':'暂停')
    $('reverse').querySelector('span').textContent=rideDirection===1?'倒车':'前进'
    $('view').querySelector('span').textContent=tail?'车头':'车尾'
    $('speed').textContent=speed+'×'
 }
 function modeUI(){
    document.body.dataset.mode=mode
    for(const b of all('#dock button'))b.setAttribute('aria-pressed',b.dataset.mode===mode?'true':'false')
    $('panoExit').hidden=mode!=='panorama'
    $('player').hidden=!playerMode()
    $('weather').disabled=playerMode()
    if(playerMode())playUI()
    currentFilm($('cinema'))
    if(mode!=='walk'||time>7)$('tips').classList.add('fade')
    closeWeather()
 }
 function nearest(){
   let min=Infinity,current=null
   for(const p of places){
     if(p.kind==='air')continue
     const d=(p.at[0]-camera.position.x)**2+(p.at[1]-camera.position.z)**2
     if(d<min){min=d;current=p}
   }
   return current
 }
 function travelPose(t){
    clock=clamp(t);roll=0;frameAspect=0
    const obj=mode==='ride'?ride:flight
    const pose=obj.position(clock,rideDirection,tail)
    camera.position.copy(pose.position)
    camera.up.copy(pose.up)
    camera.lookAt(pose.position.clone().add(pose.focus))
    camera.rotateY(-lookX);camera.rotateX(lookY)
    if(mode==='ride'){
       rig.update(clock,rideDirection)
       weather.set(seasonal(clock))
       baseFov=69+clamp((pose.speed-30)/35)*7
    }else{
       if(meta){
         const presets=[{spring:.8},{dusk:.024},{autumn:.81,dusk:.77},{snow:.94,night:.083}]
         weather.set({night:0,dusk:0,snow:0,spring:0,rain:0,autumn:0,...presets[pose.season]});frameAspect=16/9
       }else weather.set(cinematic(clock))
       baseFov=pose.fov
    }
    fit()
    $('seek').value=String(Math.round(clock*10000))
    $('clock').textContent=asTime(clock*obj.seconds)+' / '+asTime(obj.seconds)
    if(mode==='ride'){
      const now=clock>.962?'春 · 解冻':seasons[Math.min(3,Math.floor(clock*4))]
      $('playName').textContent=obj.name+' · '+now
      $('placeLabel').textContent=(obj.length*pose.u/1000).toFixed(2)+' km'
      weatherUI(clock<.265?'day':clock<.455?'rain':clock<.51?'day':clock<.755?'dusk':clock<.97?'snow':'day')
    }else{
      $('playName').textContent=meta?pose.title:'东园航拍 · '+(clock<.55?'白昼':clock<.84?'日落':'夜色')
      $('placeLabel').textContent=meta?seasons[pose.season]:'正在飞越'
      weatherUI(meta?['day','day','golden','snow'][pose.season]:clock<.55?'day':clock<.84?'dusk':'night')
    }
    $('placeName').textContent=nearest().name
 }
 function setMode(next,position=false){
    clear()
    if(mode===next&&mode==='panorama'){setMode(previous);return}
    const old=mode
    if(playerMode()){
       freeLook()
       if(rig)rig.group.visible=false
       chooseWeather(baseWeather)
       nameSpot(nearest())
       map.setLine(null,false,lineId)
       if(!position)setUrl('free')
    }
    if(next==='panorama'){
       previous=mode==='walk'?'walk':'fly';panoSpin=true
    }
    mode=next
    if(mode==='walk'&&!position&&old!=='walk'&&!(old==='panorama'&&previous==='walk')){
       const p=camera.position
       p.fromArray(physics.safe(p.x,p.z));entryHeight=false
       if(Math.abs(pitch)>.41)pitch=.05
       baseFov=59;roll=0;frameAspect=0
    }
    if(mode==='fly'&&!position&&old==='walk'){baseFov=57;roll=0;frameAspect=0}
    if(playerMode()){
       clock=0;paused=false;rideDirection=1;tail=false;lookX=lookY=0;speed=1
       if(mode==='ride'){
         setupLine(lineId)
         if(listening&&music.readyState)music.currentTime=0
       }else map.setLine(flight.plot,false,lineId)
       setUrl(mode)
       travelPose(0)
       weather.update(0,time,camera,true)
    }
    modeUI()
    syncMusic(true)
    fit()
 }
 function moveTo(spot,fromHash=false){
    if(!spot)return
    if(mode==='ride'&&!fromHash){
       jumpOnRide(...spot.at)
       return
    }
    setMode(spot.kind==='air'?'fly':'walk',true)
    perspective(spot)
    if(spot.weather&&!params.has('weather'))chooseWeather(spot.weather,true)
    if(mode==='walk'&&(meta||spot.id!=='gate'))camera.position.fromArray(physics.safe(camera.position.x,camera.position.z))
    entryHeight=!meta&&spot.id==='gate'
    nameSpot(spot)
    if(!fromHash)setUrl(spot.id)
    weather.update(0,time,camera,true)
    frame=0;distance=0
 }
 function jumpOnRide(x,z){
    lookX=lookY=0;travelPose(ride.nearest(x,z));weather.update(0,time,camera,true);syncMusic(true)
    tell('已定位到轨道的最近点')
 }
 function mapAction(type,value){
    if(type==='line'){
       setupLine(value);travelPose(0);weather.update(0,time,camera,true);syncMusic(true)
       if(mode==='ride')setUrl('ride',true)
       const v=camera.getWorldDirection(new T.Vector3())
       map.preview(camera.position.x,camera.position.z,Math.atan2(v.x,-v.z),camera.position.y)
       return
    }
    if(type==='spot'){moveTo(value);return}
    const [x,z]=value
    if(mode==='ride'){jumpOnRide(x,z);return}
    setMode('walk',true)
    const target=physics.safe(x,z);camera.position.fromArray(target)
    yaw=Math.atan2(-target[0],target[2]);pitch=.085
    baseFov=59;entryHeight=false;roll=0;frameAspect=0
    nameSpot(nearest());setUrl('free')
    if(Math.hypot(x-target[0],z-target[2])>.5)tell('已落在附近可通行的位置')
    frame=0;distance=0
 }
 map=setupMap(site,places,mapAction)
 function openMap(){
   clear();closeWeather()
   const p=camera.position
   const facing=camera.getWorldDirection(new T.Vector3())
   map.preview(p.x,p.z,Math.atan2(facing.x,-facing.z),p.y);map.open(playerMode()?nearest().id:id);syncMusic()
 }
 function setFromHash(){
    let h
    try{h=decodeURIComponent(location.hash.slice(1))}catch{h='gate'}
    if(h==='ride'||(!h&&window.CAMPUS.ride))setMode('ride')
    else if(h==='flight')setMode('flight')
    else moveTo(places.find(p=>p.id===h)||places[0],true)
 }
 function controls(e){
    if(dialog()||e.altKey||e.ctrlKey||e.metaKey)return
    if(e.target.tagName==='INPUT'&&e.code!=='Escape')return
    if(e.code==='Space'&&e.target.tagName==='BUTTON'&&!playerMode())return
    if(['Space','ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(e.code))e.preventDefault()
    keys.add(e.code)
    if(e.repeat)return
    if(mode==='panorama'&&['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown'].includes(e.code)){
       setMode(previous);keys.add(e.code)
    }
    if(e.code==='Escape'){
      if(uiMuted)hideUI(false)
      else if(!$('skyPanel').hidden)closeWeather()
      else if(playerMode())setMode('fly')
      else if(mode==='panorama')setMode(previous)
      return
    }
    if(e.code==='KeyM')openMap()
    if(e.code==='KeyH')hideUI(!uiMuted)
    if(e.code==='KeyF')setMode(mode==='fly'?'walk':'fly')
    if(e.code==='KeyV')setMode('panorama')
    if(e.code==='KeyK')capture()
    if(e.code==='KeyT')setMode('flight')
    if(e.code==='KeyR')mode==='ride'?$('restart').click():setMode('ride')
    if(e.key==='?')showHelp()
    if(playerMode()){
      if(e.code==='Space'||e.code==='KeyP'){$('pause').click();e.preventDefault()}
      if(e.code==='KeyC'&&mode==='ride')$('view').click()
      if(mode==='ride'&&['KeyW','KeyS','ArrowUp','ArrowDown'].includes(e.code)){
         rideDirection=['KeyS','ArrowDown'].includes(e.code)?-1:1
         paused=false;playUI()
      }
    }
 }
 window.addEventListener('keydown',controls)
 window.addEventListener('keyup',e=>keys.delete(e.code))
 window.addEventListener('blur',clear)
 document.addEventListener('visibilitychange',()=>{clear();syncMusic(true)})
 window.addEventListener('hashchange',setFromHash)
 window.addEventListener('pointerdown',e=>{if(!e.target.closest('#skyPanel,#weather'))closeWeather()})
 for(const d of all('dialog')){
    d.querySelector('[data-close]').onclick=()=>d.close()
    // The close event is queued until the next animation frame. Key state
    // was reset on open. Do not drop keys pressed after the dialog closed.
    d.addEventListener('close',()=>{if(!dialog())canvas.focus();syncMusic(true)})
    d.addEventListener('click',e=>{if(e.target===d)d.close()})
 }
 const rotate=(dx,dy)=>{
    const factor=pi*camera.fov/(180*innerHeight)
    if(playerMode()){
       lookX=clamp(lookX-dx*factor,-pi,pi)
       lookY=clamp(lookY+dy*factor,-1.25,1.25)
    }else{
       yaw-=dx*factor;pitch=clamp(pitch+dy*factor,-1.51,1.51)
       if(mode==='panorama')panoSpin=false
    }
    lastInput=time
 }
 const gap=()=>{
   const [a,b]=[...fingers.values()]
   return Math.hypot(a.x-b.x,a.y-b.y)
 }
 canvas.addEventListener('pointerdown',e=>{
   if(e.button>0)return
   canvas.focus();canvas.setPointerCapture(e.pointerId)
   fingers.set(e.pointerId,{x:e.clientX,y:e.clientY})
   $('tips').classList.add('fade')
 })
 canvas.addEventListener('pointermove',e=>{
   const f=fingers.get(e.pointerId)
   if(!f)return
   const before=fingers.size===2?gap():0
   const dx=e.clientX-f.x,dy=e.clientY-f.y
   f.x=e.clientX;f.y=e.clientY
   if(before&&fingers.size===2){baseFov=clamp(baseFov*before/Math.max(1,gap()),22,88);fit()}
   else if(fingers.size===1)rotate(dx,dy)
 })
 for(const event of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(event,e=>fingers.delete(e.pointerId))
 canvas.addEventListener('wheel',e=>{
   e.preventDefault()
   if(playerMode())return
   baseFov=clamp(baseFov+clamp(e.deltaY*.049,-6,6),22,88);fit()
 },{passive:false})
 canvas.ondblclick=()=>{
   if(uiMuted){hideUI(false);return}
   if(playerMode())lookX=lookY=0
   if(mode==='panorama')panoSpin=!panoSpin
 }
 const stick=$('joy')
 let stickId=null
 const stickMove=e=>{
    if(e.pointerId!==stickId)return
    const r=stick.getBoundingClientRect(),dx=e.clientX-r.left-r.width/2,dz=e.clientY-r.top-r.height/2
    const length=Math.max(Math.hypot(dx,dz),r.width*.38)
    joy.x=dx/length;joy.z=dz/length
    stick.firstElementChild.style.transform='translate('+joy.x*32+'px,'+joy.z*32+'px)'
 }
 stick.onpointerdown=e=>{stickId=e.pointerId;stick.setPointerCapture(e.pointerId);stickMove(e)}
 stick.onpointermove=stickMove
 stick.onpointerup=stick.onpointercancel=stick.onlostpointercapture=()=>{stickId=null;joy.x=joy.z=0;stick.firstElementChild.style.transform=''}
 for(const b of all('[data-key]')){
   b.onpointerdown=e=>{b.setPointerCapture(e.pointerId);keys.add(b.dataset.key)}
   b.onpointerup=b.onpointercancel=b.onlostpointercapture=()=>keys.delete(b.dataset.key)
 }


 function hideUI(on){
   uiMuted=on;document.body.classList.toggle('clean',on)
   $('show').hidden=!on
   clear()
 }
 function currentFilm(film){
   // Only link clocks that share the V08 tracks. The lightweight flight has its own path.
   const timed=playerMode()&&(meta||mode==='ride')
   const key=mode==='flight'?'flight':lineId==='lake'?'lake':'ride'
   const seconds=mode==='flight'?flight.seconds:ride?.seconds
   film.hash=timed?key+'/'+(clock*seconds).toFixed(2):''
 }
 for(const event of ['pointerdown','focus','click','auxclick','contextmenu']){
   $('cinema').addEventListener(event,()=>currentFilm($('cinema')))
 }
 function showHelp(){
   clear();closeWeather()
   currentFilm($('watch'))
   $('manual').showModal();syncMusic()
 }
 async function fullScreen(){
   if(document.fullscreenElement){await document.exitFullscreen();return}
   try{
      if(document.documentElement.requestFullscreen)await document.documentElement.requestFullscreen()
      else if(document.documentElement.webkitRequestFullscreen)document.documentElement.webkitRequestFullscreen()
      else hideUI(true)
   }catch{tell('当前浏览器不支持全屏，可使用隐藏界面')}
 }
 async function capture(){
   if(busy)return
   try{
     busy=true
     const label=id+'-'+mode,panoramic=mode==='panorama'
     let screen=canvas,format='png'
     if(panoramic){
       tell('正在生成 360° 全景图',45000)
       // Let the click complete and paint the status before the six views.
       await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))
       screen=await engine.panorama();format='jpg'
     }else engine.render(0,time,mode,true)
     const blob=await new Promise(resolve=>screen.toBlob(resolve,format==='png'?'image/png':'image/jpeg',.95))
     if(!blob)throw Error('Empty canvas output')
     save(blob,'江理东园-'+label+'-'+Date.now()+'.'+format)
     tell(panoramic?'全景图已导出':'已保存无界面截图')
   }catch(err){console.warn(err);tell('导出失败，请尝试降低画质')}
   finally{busy=false}
 }
 function record(){
   if(clip){finishRecording();return}
   clip={seconds:0,samples:[],aspect:camera.aspect}
   $('record').textContent='结束记录'
   tell('正在记录运镜，最长 15 秒')
 }
 function finishRecording(){
   if(!clip)return
   const data={fps:24,aspect:clip.aspect,format:'Three.js x y z, quaternion x y z w, vertical FOV in degrees',frames:clip.samples}
   save(new Blob([JSON.stringify(data)],{type:'application/json'}),'east-camera-'+Date.now()+'.json')
   $('record').textContent='记录运镜'
   clip=null;tell('已导出相机轨迹 JSON')
 }
 $('instructions').innerHTML=(engine.compact?[
  ['行走','左下摇杆移动，右侧拖动转头，双指缩放。'],
  ['飞行','点飞行切换模式，按右侧箭头升降。'],
  ['全景','拖动环视，双击旋转或暂停，截图导出展开图。'],
  ['地图','点小地图，选择地点或触摸任意位置。'],
  ['乘车','在地图上切换线路或跳站，双击画面回正。']
 ]:[
  ['W A S D','移动，按 Shift 加速。拖动环视，滚轮缩放。'],
  ['F · E / Q','步行与飞行切换。飞行时上升 / 下降。'],
  ['M · 地图','搜索地标或在地图上直接点选位置。'],
  ['V · 全景','双击旋转或暂停，按 K 导出等距柱状全景图。'],
  ['T / R','自动航拍 / 四季过山车，空格暂停，Esc 接管。'],
  ['乘车中','W / S 换向，C 切车尾，双击回正。M 切换线路。'],
  ['K / H','保存截图 / 隐藏界面。双击可恢复。']
 ]).map(([a,b])=>'<div><b>'+a+'</b><span>'+b+'</span></div>').join('')
 $('home').onclick=()=>{moveTo(places[0],true);setUrl(places[0].id)}
 $('sound').onclick=sound
 $('screen').onclick=fullScreen
 $('full').onclick=()=>{$('manual').close();fullScreen()}
 $('guide').onclick=showHelp
 $('quality').onchange=e=>{engine.quality(e.target.value);fit()}
 $('volume').oninput=e=>music.volume=e.target.value/100
 $('capture').onclick=capture
 $('record').onclick=()=>{$('manual').close();record()}
 $('clean').onclick=()=>{$('manual').close();hideUI(true)}
 $('snapshot').onclick=()=>{$('manual').close();capture()}
 $('resetPos').onclick=()=>{$('manual').close();moveTo(places.find(p=>p.id==='gate'),true);setUrl('gate')}
 $('show').onclick=()=>hideUI(false)
 $('mini').onclick=$('place').onclick=openMap
 $('weather').onclick=()=>{
   $('skyPanel').hidden=!$('skyPanel').hidden
   $('weather').setAttribute('aria-expanded',String(!$('skyPanel').hidden))
 }
 $('panoExit').onclick=()=>setMode(previous)
 $('prevSpot').onclick=()=>moveTo(places[(lastSpot+places.length-1)%places.length])
 $('nextSpot').onclick=()=>moveTo(places[(lastSpot+1)%places.length])
 for(const b of all('#dock button'))b.onclick=()=>{
   setMode(b.dataset.mode)
   if(mode==='fly')tell(engine.compact?'用右侧箭头升降':'自由飞行 · E 上升 / Q 下降')
   if(mode==='ride')tell('点击声音图标，聆听原创配乐《三江四时》',3100)
 }
 $('pause').onclick=()=>{paused=!paused;playUI()}
 $('restart').onclick=()=>{paused=false;lookX=lookY=0;rideDirection=1;travelPose(0);playUI();syncMusic(true)}
 $('speed').onclick=()=>{speed=speed===1?1.5:speed===1.5?.5:1;playUI()}
 $('reverse').onclick=()=>{rideDirection*=-1;lookX=lookY=0;playUI();travelPose(clock);syncMusic(true)}
 $('view').onclick=()=>{tail=!tail;lookX=lookY=0;playUI();travelPose(clock);syncMusic(true)}
 $('leave').onclick=()=>setMode('fly')
 $('seek').oninput=e=>{
   travelPose(Number(e.target.value)/10000)
   weather.update(0,time,camera,true)
   alignMusic(true)
 }
 $('seek').onchange=()=>canvas.focus()
 function step(dt){
    if(playerMode()){
      if(!paused) {
        let t=clock+dt*speed*(mode==='ride'?rideDirection/ride.seconds:1/flight.seconds)
        if(mode==='flight'&&t>=1){paused=true;t=1;playUI()}
        if(mode==='ride')t=(t+1)%1
        clock=t
      }
      if(keys.has('KeyA')||keys.has('ArrowLeft'))lookX-=dt*1.25
      if(keys.has('KeyD')||keys.has('ArrowRight'))lookX+=dt*1.25
      travelPose(clock)
      if(!paused&&frame%60===0)alignMusic()
      return
    }
    if(mode==='panorama'){
       if(panoSpin)yaw+=dt*.127
       if(keys.has('ArrowLeft'))yaw-=dt
       if(keys.has('ArrowRight'))yaw+=dt
    }else{
       const fly=mode==='fly'
       const has=(...codes)=>+codes.some(key=>keys.has(key))
       let x=has('KeyD','ArrowRight')-has('KeyA','ArrowLeft')+joy.x
       let z=has('KeyS','ArrowDown')-has('KeyW','ArrowUp')+joy.z
       let y=fly?has('KeyE')-has('KeyQ'):0
       const len=Math.hypot(x,z,y)
       const accelerated=has('ShiftLeft','ShiftRight')||(engine.compact&&len>.93)
       const v=fly?(accelerated?52:17.4):(accelerated?7.35:2.11)
       if(len>1){x/=len;y/=len;z/=len}
       const s=Math.sin(yaw),c=Math.cos(yaw)
       const p=camera.position
       if(len>.04){
          if(frameAspect){roll*=Math.exp(-dt*3);baseFov=lerp(baseFov,fly?57:59,1-Math.exp(-dt*1.8))
             if(Math.abs(roll)<.00001&&baseFov>56.9){frameAspect=0;roll=0}}
          const factor=v*dt
          const dx=(x*c-s*z)*factor,dz=(z*c+s*x)*factor
          const h=physics.move(p,dx,y*factor,dz,fly)
          distance+=factor
          if(!fly){
             bob+=dt*(accelerated?12.2:8.9)
             p.y=lerp(p.y,h+.034*Math.sin(bob),1-Math.exp(-dt*(entryHeight?2:13)))
             if(entryHeight){baseFov=lerp(baseFov,59,1-Math.exp(-dt*2.4));if(p.y<2.07)entryHeight=false}
          }
          if(distance>18&&frame%18===0)nameSpot(nearest())
          $('tips').classList.add('fade')
       }else if(!fly&&distance>0){
          const target=physics.floor(p.x,p.z)
          if(target!==null)p.y=lerp(p.y,target+1.65,1-Math.exp(-dt*(entryHeight?2:13)))
          if(entryHeight){baseFov=lerp(baseFov,59,1-Math.exp(-dt*2.4));if(p.y<2.07)entryHeight=false}
       }
    }
    camera.rotation.set(pitch,-yaw,roll,'YXZ')
    fit()
 }
 function tick(dt,force=false){
    if(busy)return
    if(!dialog()||force){time+=dt;step(dt)}
    if(frame%5===0||force){
       const dir=camera.getWorldDirection(new T.Vector3())
       map.preview(camera.position.x,camera.position.z,Math.atan2(dir.x,-dir.z),camera.position.y)
    }
    engine.render(dt,time,mode,force)
    if(clip&&!dialog()){
       const {position:p,quaternion:q}=camera
       clip.seconds+=dt
       while(clip.samples.length/24<=clip.seconds&&clip.samples.length<360){
          clip.samples.push([...p.toArray(),...q.toArray(),camera.fov].map(v=>+v.toFixed(7)))
       }
       if(clip.samples.length>=360)finishRecording()
    }
    frame++
 }
 let last=performance.now(),running=true
 function loop(now){
    const dt=Math.min(.11,Math.max(.0001,(now-last)*.001));last=now
    if(running&&!document.hidden&&!dialog())tick(dt)
    autoFrame=requestAnimationFrame(loop)
 }
 canvas.onwebglcontextlost=e=>{e.preventDefault();running=false;tell('图形上下文中断，等待恢复',8000)}
 canvas.onwebglcontextrestored=()=>location.reload()
 window.addEventListener('resize',fit)
 chooseWeather(Object.hasOwn(presets,params.get('weather'))?params.get('weather'):'day',true)
 if(params.get('line')==='lake')lineId='lake'
 setFromHash()
 // Reopen a film frame using the same continuous clock as the Blender camera.
 if(location.protocol==='file:'&&['desk','local'].includes(params.get('viewer'))){
    const link=$('watch')
    link.href=params.get('viewer')==='desk'?'../../东园放映室.html':'films.html'
    link.textContent='离线放映室 ↗'
 }
 const cue=Number(params.get('t'))
 const fromFilm=playerMode()&&params.get('t')?.trim()&&Number.isFinite(cue)&&cue>=0
 if(fromFilm){
    const duration=mode==='flight'?flight.seconds:ride.seconds
    paused=true
    travelPose(Math.min(cue,duration-1/30)/duration)
    currentFilm($('cinema'))
    weather.update(0,time,camera,true)
    playUI()
 }
 if(params.get('pano')==='1')setMode('panorama')
 if(params.get('clean')==='1')hideUI(true)
 if(params.get('quality')==='high'||params.get('quality')==='low'){
    $('quality').value=params.get('quality');engine.quality(params.get('quality'))
 }
 progress(92,'正在绘制首帧')
 tick(0,true)
 requestAnimationFrame(()=>{
   tick(0,true);progress(100,'进入东园')
   $('load').classList.add('ready')
   setTimeout(()=>$('load').hidden=true,440)
   if(!matchMedia('(prefers-reduced-motion:reduce)').matches)setTimeout(()=>$('tips').classList.add('fade'),9700)
   if(fromFilm)tell('已对齐影片时刻，点播放继续',3800)
   else if(mode==='ride')tell('点击声音图标，聆听原创配乐《三江四时》',3800)
   enableOffline($('cacheState'))
   window.dispatchEvent(new Event('campus-ready'))
 })
 // Deterministic QA interface, enabled only for local camera and navigation tests.
 if(params.get('qa')==='1'){
    window.tour={
      get:()=>({mode,id,clock,paused,tail,rideDirection,lineId,weather:baseWeather,
        music:!music.paused,musicTime:music.currentTime,listening,speed,climate:{...weather.state},
        p:camera.position.toArray(),q:camera.quaternion.toArray(),fov:camera.fov,
        ratio:camera.aspect,frame,perf:engine.stats(),time}),
      pose:spec=>{if(playerMode())setMode('fly');mode='fly';perspective(spec);modeUI();tick(0,true)},
      cam:key=>{if(playerMode())setMode('fly');mode='fly';const p=cameras.find(q=>q.id===key);perspective(p);chooseWeather(p.weather||'day',true);modeUI();tick(0,true)},
      go:key=>{moveTo(places.find(p=>p.id===key),true);tick(0,true)},
      sky:key=>{chooseWeather(key,true);tick(0,true)},
      mode:name=>{setMode(name);tick(0,true)},line:key=>{setupLine(key);tick(0,true)},
      seek:t=>{paused=true;travelPose(t);time=t*(mode==='flight'?60:ride.seconds);tick(0,true);playUI()},
      captureFrame:(t,quality=.945)=>{
        paused=true;travelPose(t);time=t*(mode==='flight'?flight.seconds:ride.seconds)
        tick(0,true)
        return {frame:canvas.toDataURL('image/jpeg',quality),pose:[...camera.position,...camera.quaternion,camera.fov]}
      },
      pause:r=>{running=!r},clean:hideUI,advance:dt=>tick(dt),quality:engine.quality,
      snapshot:(type='image/jpeg',quality=.93)=>{tick(0,true);return canvas.toDataURL(type,quality)},
      pano:async()=>{
         if(busy)throw Error('Export in progress')
         busy=true
         try{const c=await engine.panorama();return c.toDataURL('image/jpeg',.93)}
         finally{busy=false}
      }
    }
 }
 last=performance.now()
 autoFrame=requestAnimationFrame(loop)
}
start().catch(fail)
