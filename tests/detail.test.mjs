import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync as read} from 'node:fs'
import {createHash} from 'node:crypto'
import * as T from 'three'
import {atelier,vantagePoints,originalFlight} from '../src/atelier.js'
import {makeTrack} from '../src/routes.js'
import {survey} from '../src/survey.js'

const A=await atelier(read('assets/atelier.bin')),M=A.meta
const G=await survey(read('assets/survey.bin'))
const routes=JSON.parse(read('data/routes.json'))
const L=originalFlight(M),P=vantagePoints(M)
const nearly=(v,w,t=1e-4)=>assert.ok(Math.abs(v-w)<t,v+' ≠ '+w)
test('V08 architecture, plants and lighting are separate, instanced and bounded',()=>{
  assert.ok(M.meshes.length>=500)
  assert.ok(M.meshes.reduce((n,q)=>n+q[3],0)>4e6)
  assert.ok(M.trees.length>=10000&&M.cover.length>=17000)
  assert.equal(new Set(M.trees.map(t=>t[7])).size,12)
  assert.ok(A.lights.length>180)
  assert.equal(A.batches.filter(b=>b.isWater).length,1)
  assert.ok(A.batches.find(b=>/十栋|宿舍/.test(b.obj.name)))
  for(const {obj,rows,bounds} of A.batches){
    assert.ok(!bounds.isEmpty()&&Number.isFinite(bounds.getSize(new T.Vector3()).length()))
    const g=obj.geometry
    if(rows)assert.ok(obj.isInstancedMesh&&rows.length===obj.count)
    assert.equal(g.attributes.position.count,g.attributes.aKind.count)
    assert.ok(g.index.count%3===0)
    const a=g.index.array
    let max=0
    for(let i=0;i<a.length;i++)max=Math.max(max,a[i])
    assert.ok(max<g.attributes.position.count)
  }
})
test('All static cameras preserve the direction, bank and field of view of V08',()=>{
  assert.equal(P.length,67)
  assert.equal(new Set(P.map(p=>p.id)).size,P.length)
  for(const [i,p] of P.entries()){
    assert.ok(p.fov>4&&p.fov<135)
    assert.ok(p.p.every(Number.isFinite)&&p.target.every(Number.isFinite))
    const v=new T.Vector3(...p.target).sub(new T.Vector3(...p.p)).normalize()
    const q=new T.Quaternion().setFromEuler(new T.Euler(Math.asin(v.y),-Math.atan2(v.x,-v.z),p.roll,'YXZ'))
    nearly(q.angleTo(new T.Quaternion().fromArray(M.cameras[i][3]).normalize()),0)
  }
  const cam=new T.PerspectiveCamera(P[0].fov,16/9,.15,4000)
  cam.position.fromArray(P[0].p)
  cam.quaternion.fromArray(M.cameras[0][3])
  const cost=quality=>{
    A.select(cam,quality)
    return A.batches.reduce((s,{obj})=>s+(obj.visible?(Math.min(obj.geometry.index.count,obj.geometry.drawRange.count)/3)*(obj.count||1):0),0)
  }
  const h=cost(2),l=cost(0)
  assert.ok(h>50000&&h<1900000&&l<h)
})
test('Walk the full bridge and library staircase, block water, sculpture and the gateway stone',()=>{
  function walk(x,z,dx,dz,n){
    const p={x,z,y:G.height(x,z)+1.65};let top=0
    for(let i=0;i<n;i++){p.y=G.move(p,dx,0,dz);top=Math.max(p.y,top)}
    return {...p,top}
  }
  const b=walk(-114,119.5,.1,0,325)
  nearly(b.x,-81.5)
  assert.ok(b.top>6&&b.y<2.1)
  assert.ok(G.free(-98,1.45,119.5)&&!G.free(-98,4.2,119.5))
  const stair=walk(0,83,0,-.1,400)
  assert.ok(stair.top>6.4&&stair.z>45&&stair.z<52)
  assert.ok(walk(0,442,0,-.1,450).z>408)
  assert.ok(walk(0,265,0,-.1,400).z>236)
  assert.ok(G.water(95,125))
  assert.equal(G.height(95,125),null)
  const [x,y,z]=G.safe(95,125)
  nearly(G.height(x,z)+1.65,y)
  assert.ok(!G.free(0,2,406))
})

// At the opening of a sculpture the conservative 0.5 x 1 m navigation cells
// may block a camera even though the physical metal frame leaves ample space.
// Check distance in metres to the original triangles, including every instance.
function clearance(p){
  const near=new T.Vector3(),tri=new T.Triangle()
  let best=Infinity
  for(const {obj,rows,bounds} of A.batches){
    if(bounds.distanceToPoint(p)>3)continue
    const g=obj.geometry,idx=g.index,attr=g.attributes.position
    for(const {p:mat,box} of rows||[{p:obj.matrix,box:bounds}]){
      if(box.distanceToPoint(p)>3)continue
      for(let j=0;j<idx.count;j+=3){
        tri.setFromAttributeAndIndices(attr,idx.getX(j),idx.getX(j+1),idx.getX(j+2))
        tri.a.applyMatrix4(mat);tri.b.applyMatrix4(mat);tri.c.applyMatrix4(mat)
        tri.closestPointToPoint(p,near)
        best=Math.min(best,near.distanceTo(p))
      }
    }
  }
  return best
}
test('All 1800 V08 flight frames, 12 shot boundaries and narrow passes',()=>{
  assert.equal(M.shots.length,12)
  assert.equal(M.trajectory.length,1800)
  assert.equal(L.seconds,60)
  assert.equal(new Set(M.shots.map(s=>s[2])).size,4)
  let next=0
  for(const [title,,season,start,count] of M.shots){
    assert.equal(start,next)
    next+=count
    for(let i=start;i<next;i++){
      const f=L.position((i+.00001)/1800)
      assert.equal(f.title,title)
      assert.equal(f.season,season)
      nearly(f.focus.length(),1)
      const p=f.position
      const [x,y,z]=M.trajectory[i]
      nearly(p.x,x,.0001);nearly(p.y,z,.0001);nearly(p.z,-y,.0001)
      if(!G.free(p.x,p.y,p.z)){
        for(let j=-1;j<=1;j+=.25)assert.ok(clearance(L.position((i+j)/1800).position)>.39,'frame '+i)
      }
    }
  }
  assert.equal(next,1800)
  assert.equal(L.position(1).title,M.shots.at(-1)[0])
})
for(const key of ['main','lake'])test('V08 rail clearance over buildings, trees and water · '+key,()=>{
  const ride=makeTrack(routes[key],G)
  const first=ride.position(0),last=ride.position(1)
  nearly(first.position.distanceTo(last.position),0)
  for(let j=0;j<20000;j++){
    const t=j/20000,p=ride.rail.getPointAt(t)
    assert.ok(p.y-G.maxHeight(p.x,p.z,3.4)>5.7,key+' at '+j)
    assert.ok(G.free(p.x,p.y,p.z))
  }
})

test('Both V08 front seats retain the position and orientation of all 5,250 film frames',()=>{
  // Hash the seven pose components captured by scripts/capture.mjs in the
  // calibrated browser run, before the arch and facade meshes were revised.
  const digests={
    main:'034248357df97cdd26dad16c17bb383c6234bf80be59710db33196f54e616766',
    lake:'d432716392681ff56fb8b30e5ec3646a0411ad6bdcd04e13dd924501605380ac'
  }
  for(const [id,expected] of Object.entries(digests)){
    const ride=makeTrack(routes[id],G),frames=30*ride.seconds
    const cam=new T.PerspectiveCamera()
    const samples=Array.from({length:frames},(_,j)=>{
      const p=ride.position((j+.000001)/frames)
      cam.position.copy(p.position)
      cam.up.copy(p.up)
      cam.lookAt(p.position.clone().add(p.focus))
      return [...p.position,...cam.quaternion].map(x=>+x.toFixed(7))
    })
    assert.equal(createHash('sha256').update(JSON.stringify(samples)).digest('hex'),expected,id+' camera clock')
  }
})

test('Lakeside photo fit, path lamp and added architectural details',()=>{
  const match=JSON.parse(read('data/alignment.json'))
  const view=match.sunset
  const c=new T.PerspectiveCamera(view.fov,1460/642,.075,4800)
  c.position.fromArray(view.p)
  c.lookAt(...view.target)
  c.rotateZ(view.roll)
  c.updateMatrixWorld()
  const pixels=point=>{
    const v=new T.Vector3(...point).project(c)
    return [730*(1+v.x),321*(1-v.y)]
  }
  // Approximate points picked in the real photo. They constrain framing,
  // not the absolute geographic or surveying accuracy of the model.
  const sample=[
    [[-53.26,39.22,52.19],436,182],[[53.26,39.22,52.19],948,42],
    [[53.26,39.22,-52.19],1333,174],[[0,15.394,49.2],645,301],[[49.2,15.394,0],1166,303]]
  for(const [i,[p,x,y]] of sample.entries()){
    const [u,v]=pixels(p)
    assert.ok(Math.hypot(u-x,v-y)<(i<3?3.5:9))
  }
  const bulb=A.lights.find(([x,y,z])=>x>99&&x<101&&y>8&&z>115&&z<117)
  assert.ok(bulb)
  const [u,v]=pixels(bulb)
  assert.ok(Math.hypot(u-964,v-212)<5)
  assert.equal(G.free(bulb[0],1.5,bulb[2]),false)
  assert.ok(G.height(208,128)>1.2)
  assert.ok(A.batches.some(b=>b.obj.name.includes('石门廊与内门')))
  for(const {p:[x,y,z]} of Object.values(match)){
    assert.ok(G.free(x,y,z))
  }
})
