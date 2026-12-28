import assert from 'node:assert/strict'
import {test} from 'node:test'
import {readFileSync,statSync} from 'node:fs'
import {exhibitionFiles,removeRenderPath} from '../scripts/exhibition.mjs'
import config from '../data/exhibition.json' with {type:'json'}

test('The gallery covers the fixed rig, extra skies and 360° views',()=>{
  assert.equal(exhibitionFiles.length,262)
  assert.equal(new Set(exhibitionFiles).size,262)
  for(const file of exhibitionFiles.slice(2)){
    const path='assets/exhibition/'+file
    assert.ok(statSync(path).size>320,file)
    const data=readFileSync(path)
    assert.equal(data.subarray(0,2).toString('hex'),file.endsWith('.webp')?'5249':'ffd8')
  }
  assert.equal(config.extra.length,22)
  for(const id of config.extra){
    for(const kind of ['day','dusk','night','snow','thumb'])assert.ok(exhibitionFiles.includes(kind+'/'+id+'.webp'))
  }
  assert.equal(new Set([...config.panoramaDay,...config.panoramaDusk]).size,9)
})
test('Archive strips Blender worker paths while preserving the JPEG scan and other comments',()=>{
  const marker=s=>Buffer.concat([Buffer.from([255,254,0,2+s.length]),Buffer.from(s)])
  const src=readFileSync('assets/exhibition/pano/A01.jpg')
  const comment=marker('Blender:Camera:A01'),file=marker('Blender:File:/tmp/scene.blend')
  const combine=(...parts)=>Buffer.concat([src.subarray(0,2),...parts,src.subarray(2)])
  assert.deepEqual(removeRenderPath(combine(file,comment),'JPEG'),combine(comment))
  assert.throws(()=>removeRenderPath(src.subarray(0,12),'JPEG'))
})
test('Archive drops only the PNG File tag and fails closed on malformed lengths',()=>{
  const src=readFileSync('assets/noise.png')
  const value=Buffer.from('File\0/home/artist/scene.blend')
  const tag=Buffer.concat([Buffer.from([0,0,0,value.length]),Buffer.from('tEXt'),value,Buffer.alloc(4)])
  const sample=Buffer.concat([src.subarray(0,8),tag,src.subarray(8)])
  assert.deepEqual(removeRenderPath(sample,'PNG'),src)
  sample.writeUInt32BE(0xffffffff,8)
  assert.throws(()=>removeRenderPath(sample,'PNG'))
})
