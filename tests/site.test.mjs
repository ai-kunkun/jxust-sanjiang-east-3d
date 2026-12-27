import {test} from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {unpackModel} from '../src/unpack.js'
import {worldPhysics} from '../src/navigation.js'
import {makeTrack,makeFlight} from '../src/routes.js'
import {seasonal,cinematic} from '../src/climate.js'
const json=n=>JSON.parse(readFileSync(new URL('../data/'+n+'.json',import.meta.url),'utf8'))
const site=json('world')
const places=json('places').concat(site.markers)
const physics=worldPhysics(site)
const data=json('routes')

test('Web model decompresses to the editable pipeline’s GLB',()=>{
 const glb=readFileSync('models/east.glb')
 assert.equal(glb.toString('ascii',0,4),'glTF')
 assert.equal(glb.readUInt32LE(4),2)
 assert.equal(glb.readUInt32LE(8),glb.length)
 assert.ok(Buffer.from(unpackModel(readFileSync('assets/east.bin'))).equals(glb))
 const doc=JSON.parse(glb.subarray(20,20+glb.readUInt32LE(12)))
 assert.ok(doc.meshes[0].primitives.length>=30)
 const indices=doc.meshes[0].primitives.map(p=>doc.accessors[p.indices].count)
 assert.ok(indices.reduce((a,b)=>a+b,0)/3>100000)
 assert.ok(doc.asset.copyright.includes('OpenStreetMap'))
 const names=new Set(site.buildings.map(b=>b.name))
 for(const key of ['悯农堂','思源阁','图书馆','体育馆','文山楼','阅道楼','艺术中心','志远会议中心'])assert.ok(names.has(key),key)
 assert.equal(site.buildings.filter(b=>b.type==='residence').length,15)
 assert.ok(site.trees.length>2000&&site.cover.length>1800)
})

test('Landmarks have unique links, legal starts and an unobstructed exit',()=>{
 assert.equal(places.length,new Set(places.map(p=>p.id)).size)
 for(const {name,p:[x,y,z],kind,target} of places){
   assert.ok(target.every(Number.isFinite),name)
   assert.ok(physics.free(x,y,z),name+' launch is blocked')
   if(kind==='air')continue
   assert.notEqual(physics.height(x,z),null,name+' is not walkable')
   let reach=0
   for(let a=0;a<Math.PI*2;a+=Math.PI/8){
     const p={x,y,z}
     physics.move(p,4*Math.cos(a),0,4*Math.sin(a))
     reach=Math.max(reach,Math.hypot(x-p.x,z-p.z))
   }
   assert.ok(reach>3.5,name+' cannot leave the starting point')
 }
})

test('Bridge centrelines connect both banks. Side rails block falling off',()=>{
 for(const {x,z,c,s,name,length,width,rise} of physics.bridges){
   const l=length/2+1.68
   for(const dir of [-1,1]){
     const p={x:x-dir*c*l,z:z-dir*s*l,y:1.785}
     assert.notEqual(physics.height(p.x,p.z),null,name+' approach')
     const y=physics.move(p,dir*c*l,0,dir*s*l)
     assert.ok(Math.hypot(p.x-x,p.z-z)<.015,name+' midpoint')
     assert.ok(Math.abs(y-1.65-.108-rise)<.01,name+' deck')
     physics.move(p,dir*c*l,0,dir*s*l)
     assert.ok(Math.hypot(p.x-x-dir*c*l,p.z-z-dir*s*l)<.015,name+' exit')
   }
   assert.equal(physics.floor(x-s*width/2,z+c*width/2),null,name+' rail')
 }
})
test('Walk up and down the library, gym and grandstand steps without clipping',()=>{
 for(const [x,z,a,w,d,top,base] of site.steps){
    if(top===base)continue
    const u=Math.sin(a),v=-Math.cos(a),p={x:x-u,y:1.78,z:z-v}
    const length=d+(top===4.83?.915:1.5)
    assert.notEqual(physics.height(p.x,p.z),null)
    const eye=physics.move(p,u*length,0,v*length)
    assert.ok(Math.abs(eye-1.65-top)<.075,[x,z,a,top,eye])
    physics.move(p,-u*length,0,-v*length)
    assert.ok(Math.hypot(p.x-x+u,p.z-z+v)<.02,[x,z,a])
 }
})
test('Walls, ponds, corridors, sliding and safe landing',()=>{
 assert.equal(physics.height(0,0),null)
 assert.equal(physics.free(0,15,0),false)
 assert.equal(physics.free(0,30,0),false)
 assert.equal(physics.free(0,48,0),true)
 assert.equal(physics.water(85,-101),true)
 assert.equal(physics.height(85,-101),null)
 assert.equal(physics.free(85,2,-101),true)
 const p={x:0,y:1.78,z:432}
 physics.move(p,0,0,-100)
 assert.ok(p.z>403.5&&p.z<406)
 physics.move(p,4,0,-7)
 assert.ok(p.x>3.99&&p.z>403.5)
 for(const b of site.buildings.filter(b=>b.type==='gallery')){
    const x=b.rings[0].reduce((n,v)=>n+v[0]/b.rings[0].length,0)
    const z=b.rings[0].reduce((n,v)=>n+v[1]/b.rings[0].length,0)
    assert.notEqual(physics.height(x,z),null,b.name)
    assert.equal(physics.free(x,10,z),false,b.name)
 }
 for(const [x,z] of [[0,0],[85,-101],[68,-364],[135,246],[530,452],[-800,-721],[-420,153],[68,-611]]){
    const [u,y,v]=physics.safe(x,z)
    assert.notEqual(physics.height(u,v),null)
    assert.ok(Math.abs(physics.height(u,v)+1.65-y)<.001)
 }
})

for (const name of ['main','lake','flight']){
 test(name+' • camera clearance, banking, finite orientations and smoothness',t=>{
  const flight=name==='flight'
  const track=flight?makeFlight(data[name]):makeTrack(data[name],physics)
  let clearance=1000,maxRate=0,prev
  const samples=6000
  for(let i=0;i<=samples;i++){
    const q=track.position(i/samples),p=q.position
    assert.ok(p.toArray().every(Number.isFinite))
    const h=p.y-physics.maxHeight(p.x,p.z,2)
    clearance=Math.min(clearance,h)
    assert.ok(h>4,name+' not enough headroom at '+i)
    assert.ok(Math.abs(q.focus.length()-1)<.001)
    assert.ok(q.up.y>.49)
    assert.ok(Math.abs(q.bank)<=.54)
    if(prev)maxRate=Math.max(maxRate,q.focus.angleTo(prev)*samples/track.seconds*180/Math.PI)
    prev=q.focus
  }
  t.diagnostic('Min clearance '+clearance.toFixed(2)+' m. Peak turn rate '+maxRate.toFixed(1)+' deg/s.')
  assert.ok(maxRate<(flight?46:120))
  if(flight)return
  assert.ok(track.position(1).position.distanceTo(track.position(0).position)<1e-6)
  for(const u of [.014,.1,.29,.5,.91]){
    const pose=track.position(u)
    const reversed=track.position(u,-1)
    assert.ok(pose.focus.dot(reversed.focus)<-.50)
    const tail=track.position(u,1,true)
    assert.ok(pose.position.distanceTo(tail.position)>6)
    const jump=track.position(track.nearest(pose.position.x,pose.position.z))
    assert.ok(Math.hypot(jump.position.x-pose.position.x,jump.position.z-pose.position.z)<10)
  }
 })
}
test('Seasonal weather varies continuously and stays in range',()=>{
 const names=['spring','rain','autumn','snow']
 for(const [k,phase] of [.1,.36,.57,.87].entries()){
    assert.ok(seasonal(phase)[names[k]]>.7)
 }
 for(let i=1;i<=2400;i++){
    for(const state of [seasonal,cinematic]){
      const now=state(i/2400),prev=state((i-1)/2400)
      for(const key of names.concat('night','dusk')){
        assert.ok(now[key]>=0&&now[key]<=1)
        assert.ok(Math.abs(now[key]-prev[key])<.02)
      }
    }
 }
})
