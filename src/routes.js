import * as T from 'three'
import { trainCars,spacing,carCount } from './train.js'

const up=new T.Vector3(0,1,0)
const mod=x=>((x%1)+1)%1
export const clamp=(x,a=0,b=1)=>Math.max(a,Math.min(b,x))
export const smooth=x=>clamp(x)**2*(3-2*clamp(x))
const spline=(p,loop)=>new T.CatmullRomCurve3(p.map(q=>new T.Vector3(...q)),loop,'centripetal')
const mix=(a,b,t)=>a+(b-a)*t
function sample(arr,x){
  const k=clamp(x)*(arr.length-1),j=Math.floor(k)
  return mix(arr[j],arr[Math.min(j+1,arr.length-1)],k-j)
}

export function sampleCentreline(cfg){
  const path=spline(cfg.track,true)
  path.arcLengthDivisions=3600
  const steps=Math.ceil(path.getLength()/1.6)
  return Array.from({length:steps},(_,i)=>path.getPointAt(i/steps))
}

export function makeTrack(cfg,physics){
  const points=sampleCentreline(cfg),steps=points.length
  // Film and WebGL must use the same profile. Re-sampling only a few taller
  // parapets changes the spline's arc length and hence timing around the loop.
  // Uncalibrated routes and the lightweight tour still fit the current terrain.
  const profile=physics.railProfile?.(cfg,steps)
  const floor=points.map((p,i)=>(profile?profile[i]:physics.maxHeight(p.x,p.z,4.2))+6.6)
  for(let i=0;i<steps;i++){
    const p=points[i]
    for(let j=-91;j<=91;j++)p.y=Math.max(p.y,floor[(steps+i+j)%steps]-.011*j*j)
  }
  for(let k=0;k<5;k++){
    const values=points.map((p,j)=>(points[(j+steps-1)%steps].y+2*p.y+points[(j+1)%steps].y)/4)
    points.forEach((p,j)=>p.y=values[j])
  }
  const rail=new T.CatmullRomCurve3(points,true,'catmullrom',.5)
  rail.arcLengthDivisions=steps*2
  const length=rail.getLength()
  const times=[0]
  const localTangent=p=>rail.getPointAt(mod(p+4/length)).sub(rail.getPointAt(mod(p-4/length))).normalize()
  const bankAt=u=>{
    const d1=localTangent(u-14/length),d2=localTangent(u+14/length)
    return clamp(d1.cross(d2).y*1.12,-.53,.53)
  }
  const N=1400
  for(let i=1;i<=N;i++){
    const u=(i-.5)/N,p=rail.getPointAt(u)
    const grade=localTangent(u).y
    const speed=Math.sqrt(Math.max(320,1650-16.25*p.y))*(1-.23*grade)*(1-.59*Math.abs(bankAt(u)))
    times.push(times[i-1]+1/speed)
  }
  const end=times[N];times.forEach((t,i)=>times[i]=t/end)
  function distanceAt(t){
    const v=mod(t)
    let a=0,b=N
    while(a+1<b){let j=(a+b)>>1;if(times[j]<v)a=j;else b=j}
    return (a+(v-times[a])/(times[b]-times[a]))/N
  }
  function frame(u){
    u=mod(u)
    const p=rail.getPointAt(u),tangent=localTangent(u),bank=bankAt(u)
    const right=tangent.clone().cross(up).normalize().applyAxisAngle(tangent,-bank)
    const normal=right.clone().cross(tangent).normalize()
    return {p,tangent,right,normal,bank}
  }
  function position(t,direction=1,tail=false){
    const u=mod(distanceAt(t)-(tail?direction*spacing*(carCount-1)/length:0))
    const {p,tangent,normal,bank}=frame(u)
    const look=rail.getPointAt(mod(u+direction*14/length)).sub(p).normalize()
    const focus=tangent.multiplyScalar(direction).lerp(look,.74).normalize()
    const position=p.addScaledVector(normal,tail?1.87:1.61)
    return {position,focus,up:normal,bank,u,speed:length*mod(distanceAt(t+.0001)-distanceAt(t))/(cfg.seconds*.0001)}
  }
  const plot=rail.getSpacedPoints(600).map(p=>[p.x,p.z])
  function nearest(x,z){
    let dis=Infinity,v=0
    plot.forEach(([a,b],j)=>{const d=(x-a)**2+(z-b)**2;if(d<dis){dis=d;v=j/(plot.length-1)}})
    return sample(times,v)
  }
  return {rail,frame,length,plot,position,nearest,seconds:cfg.seconds,distanceAt,name:cfg.name,stops:cfg.stops}
}

export function makeFlight(cfg){
  const path=spline(cfg.path,false),targets=spline(cfg.targets,false)
  function at(t){
    const u=clamp(t)
    const position=path.getPoint(u)
    const focus=targets.getPoint(u).sub(position).normalize()
    const fov=36.271+20*smooth(u/.15)-9*smooth((u-.84)/.16)
    return {position,focus,up,bank:0,fov}
  }
  return {position:at,seconds:cfg.seconds,plot:path.getPoints(240).map(p=>[p.x,p.z])}
}

export function addTrack(track,physics,scene,light=false){
  const group=new T.Group()
  group.name='Seasonal ride'
  const steel=new T.MeshStandardMaterial({color:0xc1d1d2,roughness:.33,metalness:.33})
  const coral=new T.MeshStandardMaterial({color:0xce4832,roughness:.49,metalness:.1})
  const graphite=new T.MeshLambertMaterial({color:0x21474f})
  const n=Math.ceil(track.length/1.52)
  const frames=Array.from({length:n},(_,i)=>track.frame(i/n))
  for(const side of [-1,0,1]){
    const points=frames.map(({p,right,normal})=>p.clone().addScaledVector(right,side*.67).addScaledVector(normal,side?0:-.43))
    const curve=new T.CatmullRomCurve3(points,true,'catmullrom',.5)
    curve.arcLengthDivisions=n
    const mesh=new T.Mesh(new T.TubeGeometry(curve,n,side?.099:.192,light?5:8,true),side?steel:coral)
    mesh.castShadow=mesh.receiveShadow=true
    group.add(mesh)
  }
  const ties=new T.InstancedMesh(new T.BoxGeometry(1.68,.124,.146),coral,n)
  const joints=new T.InstancedMesh(new T.BoxGeometry(.765,.113,.119),coral,n*2)
  const supports=[]
  frames.forEach(({p,tangent,right,normal},i)=>{
    const mat=new T.Matrix4().makeBasis(right,normal,tangent.clone().negate())
    mat.setPosition(p.clone().addScaledVector(normal,-.177))
    ties.setMatrixAt(i,mat)
    for(let k=0;k<2;k++){
       const s=k*2-1
       const joint=mat.clone().multiply(new T.Matrix4().makeRotationZ(s*.45))
       joint.setPosition(p.clone().addScaledVector(right,.339*s).addScaledVector(normal,-.307))
       joints.setMatrixAt(i*2+k,joint)
    }
    if(i%13)return
    const h=physics.height(p.x,p.z)
    if(h===null||h>.3||physics.maxHeight(p.x,p.z,1.72)>1.22)return
    if(track.plot.some(([x,z],j)=>Math.min(Math.abs(j/600-i/n),1-Math.abs(j/600-i/n))*track.length>12&&Math.hypot(x-p.x,z-p.z)<4.1))return
    supports.push(new T.Matrix4().makeScale(.35,p.y-.46,.35).setPosition(p.x,(p.y-.46)/2,p.z))
  })
  const piers=new T.InstancedMesh(new T.CylinderGeometry(.68,1,1,7),graphite,supports.length)
  supports.forEach((v,i)=>piers.setMatrixAt(i,v))
  group.add(ties,piers,joints)
  const train=trainCars(group,light)
  scene.add(group)
  const axis=new T.Matrix4()
  const update=(t,d=1)=>{
    const u=track.distanceAt(t)
    for(let j=0;j<train.length;j++){
      const f=track.frame(u-j*d*spacing/track.length)
      const car=train[j]
      car.position.copy(f.p)
      car.quaternion.setFromRotationMatrix(axis.makeBasis(f.right,f.normal,f.tangent.negate()))
      if(d===-1)car.rotateY(Math.PI)
    }
  }
  return {group,update,dispose(){
    group.removeFromParent()
    group.traverse(o=>{if(o.isMesh){o.geometry.dispose();o.material.dispose();o.dispose?.()}})
  }}
}
