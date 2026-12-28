// Store the height envelope with the film so architecture revisions never
// silently retime a finished ride. See docs/V08.md before changing a profile.
import {readFile,writeFile} from 'node:fs/promises'
import {createHash} from 'node:crypto'
import {survey} from '../src/survey.js'
import {sampleCentreline} from '../src/routes.js'

const [src,target]=process.argv.slice(2)
if(!src||!target)throw Error('Usage: node scripts/rail-profiles.mjs SURVEY.bin OUTPUT.json')
const buf=await readFile(src),physics=await survey(buf)
const cfg=JSON.parse(await readFile('data/routes.json','utf8'))
const routes=['main','lake'].map(id=>{
  const points=sampleCentreline(cfg[id])
  const runs=[]
  for(const p of points){
    const h=physics.maxHeight(p.x,p.z,4.2)
    if(h===runs.at(-1)?.[1])runs.at(-1)[0]++
    else runs.push([1,h])
  }
  console.log(id,points.length,'points in',runs.length,'runs')
  return {id,track:cfg[id].track,steps:points.length,runs}
})
const source=createHash('sha256').update(buf).digest('hex')
await writeFile(target,JSON.stringify({source,routes})+'\n')
