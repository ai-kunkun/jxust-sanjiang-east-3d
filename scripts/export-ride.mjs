// Produce the same steelwork, cars, bank angles and acceleration profile for
// the editable Blender scene as for the front seat in the web tour.
import * as T from 'three'
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs'
import {dirname} from 'node:path'
import {gzipSync} from 'node:zlib'
import {makeTrack,addTrack,clamp} from '../src/routes.js'
import {survey} from '../src/survey.js'

const filename=process.argv[2]||'.tmp/rail.bin',id=process.argv[3]||'main'
if(!['main','lake'].includes(id))throw Error('Choose main or lake')
const G=await survey(readFileSync('assets/survey.bin'))
const ride=makeTrack(JSON.parse(readFileSync('data/routes.json'))[id],G)
const rig=addTrack(ride,G,new T.Scene(),false)
const fps=30,n=ride.seconds*fps
const meta={fps,n,title:ride.name,meshes:[]}
const parts=[]
function put(data){parts.push(Buffer.from(data.buffer,data.byteOffset,data.byteLength))}
const cars=rig.group.children.filter(o=>o.name.startsWith('车厢'))
const rails=rig.group.children.filter(o=>!cars.includes(o))
const labels=['钢轨 L','龙骨','钢轨 R','轨枕','支柱','斜撑','列车']
for(const [j,o] of [...rails,cars[0]].entries()){
  const g=o.geometry
  const p=g.attributes.position.array
  const f=g.index?new Uint32Array(g.index.array):Uint32Array.from({length:p.length/3},(_,i)=>i)
  const color=g.attributes.color?.array
  const m=o.instanceMatrix?.array
  meta.meshes.push([labels[j],p.length/3,f.length/3,m?m.length/16:0,o.material.color.toArray(),!!color])
  put(p);put(f)
  if(color)put(color)
  if(m)put(m)
}
const cam=new T.PerspectiveCamera()
const motion=new Float32Array((1+n)*36)
for(let i=0;i<=n;i++){
  const t=i/n,f=ride.position(t)
  cam.position.copy(f.position);cam.up.copy(f.up)
  cam.lookAt(f.position.clone().add(f.focus))
  rig.update(t)
  const raw=69+clamp((f.speed-30)/35)*7
  // Match fit() on the 16:9 tour, whose base angle is defined for a 1.75 viewport.
  const fov=2*Math.atan(Math.tan(raw*Math.PI/360)*(1.75*9/16))*180/Math.PI
  motion.set([...f.position,...cam.quaternion,fov,...cars.flatMap(o=>[...o.position,...o.quaternion])],36*i)
}
put(motion)
const desc=Buffer.from(JSON.stringify(meta)),head=Buffer.alloc(8)
head.write('JXR1');head.writeUInt32LE(desc.length,4)
mkdirSync(dirname(filename),{recursive:true})
writeFileSync(filename,gzipSync(Buffer.concat([head,desc,...parts]),{level:7}))
console.log('Saved',filename,meta.title,n,'frames,',cars.length,'cars')
