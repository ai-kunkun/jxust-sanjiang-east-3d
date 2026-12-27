import fs from 'node:fs'
import {worldPhysics} from '../src/navigation.js'
import {makeTrack,makeFlight} from '../src/routes.js'
const data=n=>JSON.parse(fs.readFileSync('data/'+n+'.json','utf8'))
const physics=worldPhysics(data('world'))
for(const {name,p:[x,y,z],kind} of data('places').concat(data('world').markers)){
  if (!physics.free(x,y,z)||(!physics.height(x,z)&&kind!=='air'))console.log(name,physics.height(x,z),physics.free(x,y,z),physics.safe(x,z))
}
const routes=data('routes')
for(const id of Object.keys(routes)){
  const isFlight=id==='flight'
  const d=isFlight?makeFlight(routes[id]):makeTrack(routes[id],physics)
  let low=999,peak=0,points=[],speed=0,prev
  for(let i=0;i<6000;i++){
    const {position:p,focus:f}=d.position(i/6000)
    const floor=physics.maxHeight(p.x,p.z,2)
    let h=p.y-floor
    if(h<low){low=h;points=[i/6000,...p.toArray(),floor]}
    if(prev)peak=Math.max(peak,f.angleTo(prev))
    prev=f
  }
  console.log(id,d.length,low,points,peak)
}
