import {icon} from './icons.js'
import {clamp} from './routes.js'

const $=id=>document.getElementById(id)
const center=[-124,-115]
export function drawPlan(ctx,site,mode='map'){
  const path=(points,closed=false)=>{
    ctx.beginPath()
    for(const [x,z] of points)ctx.lineTo(x,z)
    if(closed)ctx.closePath()
  }
  function paint(points,color,stroke,weight=1){
    path(points,true)
    ctx.fillStyle=color;ctx.fill()
    if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=weight;ctx.stroke()}
  }
  function disk(x,z,r,fill){ctx.beginPath();ctx.arc(x,z,r,0,2*Math.PI);ctx.fillStyle=fill;ctx.fill()}
  ctx.fillStyle='#e9eeea';ctx.fillRect(-3400,-3400,6800,6800)
  ctx.lineJoin='round';ctx.lineCap='round'
  ctx.strokeStyle='#dce5df';ctx.lineWidth=1.15
  for(let i=-1800;i<1800;i+=50){
    path([[i,-1800],[i,1800]]);ctx.stroke()
    path([[-1800,i],[1800,i]]);ctx.stroke()
  }
  paint(site.boundary,'#cfe6ce','#9bc4ad',2)
  for(const [x,z,r] of site.plots)disk(x,z,r,'#f5f1db')
  paint([[-49,446],[49,446],[49,304],[24,304],[24,248],[84,248],[84,211],[14,211],[14,73],[-24,73],[-24,206],[-84,206],[-84,248],[-26,248],[-26,306],[-49,306]],'#f3e7cb')
  paint([[-27,316],[27,316],[27,387],[-27,387]],'#93cc89')
  disk(-4,227,33,'#f0dba9')
  for(const [outer] of site.water)paint(outer,'#72c4d7','#73bed1',1.6)
  for(const [,w,p,k] of site.roads) {
    path(p)
    ctx.strokeStyle=k==='residential'?'#fcfdfb':k==='service'?'#f1f7f2':'#f4f5dc'
    ctx.lineWidth=w*(mode==='mini'?1.19:1);ctx.stroke()
  }
  for(const [type,p] of site.courts){
    paint(p,type==='track'?'#dc8863':'#7ebda9','#fff',1.4)
    if(type==='track'){
      ctx.beginPath();ctx.roundRect(409,224,73,167,36)
      ctx.fillStyle='#81bb84';ctx.fill();ctx.strokeStyle='#fff';ctx.stroke()
    }
  }
  for(const [x,z,h,k] of site.trees){
    disk(x,z,h*.48,k===3?'#86b995':'#a4ce9e')
  }
  for(const b of site.buildings){
    const color=b.type==='landmark'?'#51888e':b.type==='sport'?'#c4a27f':b.type==='residence'?'#d5b598':'#9eafb1'
    for(const [i,r] of b.rings.entries())paint(r,i?'#e3f0dd':color,i?'#d6eae2':'#ffffffdf',1.62)
  }
  disk(68,-364,7,'#c7855e')
  paint([[-8,222],[0,222],[0,231],[-8,231]],'#b23e36')
  paint([[-18,396],[18,396],[18,403],[-18,403]],'#906445')
}
export function setupMap(site,places,action) {
 const map=$('plan'),mini=$('miniMap'),pop=$('mapDialog')
 const buffer=document.createElement('canvas')
 buffer.width=buffer.height=2400
 const b=buffer.getContext('2d')
 b.translate(1200,1200)
 drawPlan(b,site,'mini')
 const view={x:center[0],z:center[1],zoom:1}
 let frame,points=[],marker={x:0,z:435,yaw:0},line=null,ride=false,active='gate',filtered=places
 function arrow(c,x,y,angle,r){
    c.save();c.translate(x,y);c.rotate(angle)
    c.beginPath();c.moveTo(0,0);c.arc(0,0,r*3.74,-Math.PI*.684,-Math.PI*.316);c.closePath()
    const fill=c.createRadialGradient(0,0,0,0,0,r*3.74)
    fill.addColorStop(0,'#008b9db0');fill.addColorStop(1,'#1986aa00')
    c.fillStyle=fill;c.fill()
    c.beginPath();c.moveTo(0,-r*1.18);c.lineTo(-r*.75,r*.8);c.lineTo(0,r*.44);c.lineTo(r*.75,r*.8);c.closePath()
    c.lineJoin='round';c.lineWidth=r*.23;c.strokeStyle='white';c.fillStyle='#006b75';c.fill();c.stroke();c.restore()
 }
 function path(c,p,width){
    if(!p)return
    c.beginPath()
    for(const [x,z,cut] of p)cut?c.moveTo(x,z):c.lineTo(x,z)
    c.lineWidth=width*1.9;c.strokeStyle='#ffffffcc';c.stroke()
    c.lineWidth=width;c.strokeStyle='#e46543';c.stroke()
 }
 function preview(x,z,yaw,altitude=1.7){
    marker={x,z,yaw}
    const c=mini.getContext('2d')
    c.setTransform(1,0,0,1,0,0)
    c.fillStyle='#e4eee6';c.fillRect(0,0,384,304)
    const scale=Math.min(ride?.43:.79,284/(310+altitude*3.37))
    // Give the visible part of the campus most of the inset, keeping the viewer in frame.
    const px=192+clamp((x-clamp(x,-651,401))*scale,-128,128)
    const pz=154+clamp((z-clamp(z,-513,330))*scale,-94,83)
    c.save();c.translate(px,pz);c.scale(scale,scale);c.translate(-x,-z)
    c.drawImage(buffer,-1200,-1200);path(c,line,5/scale);c.restore()
    arrow(c,px,pz,yaw,24)
 }
 function draw(){
    if(!pop.open)return
    const w=map.clientWidth,h=map.clientHeight,k=Math.min(devicePixelRatio,2.25)
    if(!w||!h)return
    map.width=Math.round(w*k);map.height=Math.round(h*k)
    const c=map.getContext('2d')
    const s=Math.min((w-31)/1420,(h-28)/1270)*view.zoom
    frame={w,h,s}
    const to=(x,z)=>[w*.5+(x-view.x)*s,h*.5+(z-view.z)*s]
    c.setTransform(k,0,0,k,0,0)
    c.save();c.translate(w*.5,h*.5);c.scale(s,s);c.translate(-view.x,-view.z)
    drawPlan(c,site)
    path(c,line,2.6/s);c.restore()
    c.save();c.translate(w-37,39);c.rotate(.5014)
    c.fillStyle='#185b54';c.textAlign='center';c.font='650 11px system-ui';c.fillText('N',0,-13)
    c.beginPath();c.moveTo(0,-9);c.lineTo(7,11);c.lineTo(0,7);c.lineTo(-7,11);c.closePath();c.fill()
    c.restore()
    let drawn=[]
    points=[]
    const order=['gate','library','track','bridge','north','fenghua','zhengmao','arts','gym','wenshan','square','park','labs','east','yuedao','lake','exchange']
    const list=[...new Set([active,...order,...places.map(p=>p.id)])].map(id=>places.find(p=>p.id===id)).filter(p=>p&&p.kind!=='air')
    for(const p of list){
      const [x,z]=to(...p.at)
      if(x<0||z<0||x>w||z>h)continue
      const chosen=p.id===active
      const size=w<450?11:12
      c.font='600 '+size+'px "PingFang SC",system-ui'
      const tw=c.measureText(p.name).width+14
      const dx=clamp(x,tw/2+3,w-tw/2-3)
      const dz=z-18
      const overlaps=drawn.some(([a,b,r])=>Math.abs(a-dx)<(tw+r)/2+3&&Math.abs(dz-b)<24)
      const labeled=!overlaps&&(view.zoom>1.19||order.includes(p.id)||chosen)&&dz>10
      if(labeled){
        c.fillStyle=chosen?'#077665':'rgba(255,255,255,.94)'
        c.beginPath();c.roundRect(dx-tw/2,dz-10,tw,20,6);c.fill()
        c.fillStyle=chosen?'white':'#254d4a';c.textAlign='center';c.textBaseline='middle'
        c.fillText(p.name,dx,dz)
        drawn.push([dx,dz,tw])
      }
      c.beginPath();c.arc(x,z,chosen?5.7:3.72,0,Math.PI*2)
      c.fillStyle=chosen?'#d85632':'#297c75';c.fill();c.lineWidth=1.36;c.strokeStyle='white';c.stroke()
      points.push({x,z,p,dx,dz,tw,labeled})
    }
    arrow(c,...to(marker.x,marker.z),marker.yaw,10.6)
 }
 function names(){
    const text=$('search').value.toLowerCase().replace(/[号栋楼\s#-]+/g,'')
    filtered=places.filter(p=>(p.name+p.description+p.id).toLowerCase().replace(/[号栋楼\s#-]+/g,'').includes(text))
    if(ride)filtered=filtered.filter(p=>p.kind!=='air')
    const list=$('placeList')
    list.replaceChildren()
    for(const p of filtered) {
       const button=document.createElement('button')
       if(p.id===active)button.classList.add('active')
       button.dataset.spot=p.id
       button.innerHTML='<span class="num">'+(p.v08?p.id:String(places.filter(q=>!q.v08).indexOf(p)+1).padStart(2,'0'))+'</span><span><strong>'+p.name+'</strong><small>'+p.description+'</small></span>'+icon('right')
       button.onclick=()=>{pop.close();action('spot',p)}
       list.append(button)
    }
    if(!filtered.length)list.textContent='没有找到该地标，试试其他楼名'
    list.scrollTop=0
 }
 function setLine(data,travel,lineId){
    line=data;ride=travel
    $('lines').hidden=!ride
    document.querySelectorAll('[data-line]').forEach(b=>b.classList.toggle('active',b.dataset.line===lineId))
    $('mapPane').querySelector('.mapHint').textContent=ride?'点地图跳到最近的轨道':'点地图传送 · 拖动平移'
    draw()
 }
 function reset(){Object.assign(view,{x:center[0],z:center[1],zoom:1});draw()}
 function open(id){
    active=id
    $('search').value=''
    names();pop.showModal();reset()
 }
 function zoom(scale,u=0,v=0){
   if(!frame)return
   const prev=view.zoom
   view.zoom=clamp(prev*scale,.91,6)
   view.x+=u*(1-prev/view.zoom)/frame.s;view.z+=v*(1-prev/view.zoom)/frame.s
   draw()
 }
 let fingers=new Map(),moved=false,origin
 const pinch=()=>{let [a,b]=[...fingers.values()];return Math.hypot(a.x-b.x,a.y-b.y)}
 map.onwheel=e=>{e.preventDefault();zoom(Math.exp(-e.deltaY*.0018),e.offsetX-frame.w/2,e.offsetY-frame.h/2)}
 map.onpointerdown=e=>{
   map.setPointerCapture(e.pointerId);fingers.set(e.pointerId,{x:e.clientX,y:e.clientY})
   moved=fingers.size>1;origin=[e.clientX,e.clientY]
 }
 map.onpointermove=e=>{
   const f=fingers.get(e.pointerId);if(!f)return
   const dist=fingers.size===2?pinch():0
   const dx=e.clientX-f.x,dy=e.clientY-f.y
   f.x=e.clientX;f.y=e.clientY
   if(!moved&&Math.hypot(f.x-origin[0],f.y-origin[1])<5)return
   moved=true
   if(dist>0){zoom(pinch()/dist);return}
   view.x=clamp(view.x-dx/frame.s,-790,536);view.z=clamp(view.z-dy/frame.s,-694,445);draw()
 }
 map.onpointerup=e=>{
   if(!fingers.has(e.pointerId))return
   fingers.delete(e.pointerId)
   if(moved||fingers.size)return
   const {left,top}=map.getBoundingClientRect(),x=e.clientX-left,z=e.clientY-top
   const point=points.find(p=>p.labeled&&Math.abs(x-p.dx)<=p.tw/2&&Math.abs(z-p.dz)<11)||points.find(p=>Math.hypot(p.x-x,p.z-z)<10)
   pop.close()
   if(point)action('spot',point.p)
   else action('coords',[view.x+(x-frame.w/2)/frame.s,view.z+(z-frame.h/2)/frame.s])
 }
 map.onpointercancel=()=>fingers.clear()
 $('plus').onclick=()=>zoom(1.39)
 $('minus').onclick=()=>zoom(1/1.39)
 $('locate').onclick=reset
 $('search').oninput=names
 $('search').onkeydown=e=>{
   if(e.key!=='Enter'||e.isComposing)return
   e.preventDefault();e.stopPropagation()
   $('placeList').querySelector('button')?.click()
 }
 document.querySelectorAll('[data-line]').forEach(b=>b.onclick=()=>action('line',b.dataset.line))
 new ResizeObserver(draw).observe(map)
 return {open,preview,setLine,draw,close:()=>pop.close()}
}
