// Derive a static, lazy-loading exhibition from verified Cycles render files.
// All paths are relative so the high-resolution archive also runs from file://.
import {readFile,writeFile,mkdir,copyFile,stat} from 'node:fs/promises'
import {existsSync} from 'node:fs'
import {extname,dirname,join,resolve} from 'node:path'
import {execFile} from 'node:child_process'
import {promisify} from 'node:util'
import {fileURLToPath} from 'node:url'
import {gunzipSync} from 'node:zlib'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {panoramas} from './panoramas.mjs'

const run=promisify(execFile)
const root=resolve(dirname(fileURLToPath(import.meta.url)),'..')
const dir=resolve(root,'assets/exhibition')
const conf=JSON.parse(await readFile(join(root,'data/exhibition.json')))
const bytes=gunzipSync(await readFile(join(root,'assets/atelier.bin')))
const {cameras}=JSON.parse(bytes.subarray(8,8+bytes.readUInt32LE(4)).toString())
const shots=cameras.map(([id,title,p])=>({
  id,title:conf.captions[id]||title,h:Math.round(p[1]*10)/10,
  modes:conf.extra.includes(id)?['day','dusk','night','snow']:['day','dusk'],
  pano:conf.panoramaDay.includes(id)||conf.panoramaDusk.includes(id)
})).concat(conf.portraits.map(([id,title,weather])=>({id,title,modes:['hero'],weather})))
const panoramasList=[...conf.panoramaDay,...conf.panoramaDusk]
const names=shots.flatMap(row=>row.modes.map(mode=>[mode,row.id]))
const pics=[...names,...panoramasList.map(id=>['pano',id])]
const webfiles=[...names.map(([m,k])=>m+'/'+k+'.webp'),...shots.map(r=>'thumb/'+r.id+'.webp'),...panoramasList.map(k=>'pano/'+k+'.jpg')]
const sha=b=>createHash('sha256').update(b).digest('hex')
const websize=(w,h)=>'scale='+w+':'+h+':flags=lanczos'
const ff=process.env.FFMPEG||'ffmpeg'
const argsFlag=key=>process.argv.indexOf(key)
const srcPath=(m,k)=>m+'/'+k+(m==='hero'?'.png':'.jpg')
async function encode(src,dest,filters,quality){
  await mkdir(dirname(dest),{recursive:true})
  const codec=extname(dest)==='.jpg'?['-c:v','mjpeg','-q:v','4']:['-c:v','libwebp','-quality',String(quality),'-compression_level','4']
  await run(ff,['-v','error','-nostdin','-y','-threads','2','-i',src,'-filter_threads','1','-vf',filters,'-frames:v','1',...codec,dest])
}
// Blender writes the render worker's absolute scene path into PNG tEXt
// chunks and JPEG comments. Drop just the path, keeping IDAT and scan data intact.
export function removeRenderPath(input,format){
  if(format==='PNG'){
    const chunks=[input.subarray(0,8)]
    assert.equal(input.subarray(0,8).toString('hex'),'89504e470d0a1a0a')
    for(let i=8;i<input.length;){
      const end=i+12+input.readUInt32BE(i)
      assert.ok(end<=input.length)
      const kind=input.toString('ascii',i+4,i+8)
      if(!(['tEXt','iTXt','zTXt'].includes(kind)&&input.toString('ascii',i+8,i+13)==='File\0'))chunks.push(input.subarray(i,end))
      i=end
    }
    return Buffer.concat(chunks)
  }
  assert.equal(format,'JPEG')
  assert.equal(input.readUInt16BE(0),0xffd8)
  const parts=[input.subarray(0,2)]
  let i=2
  while(i+4<=input.length){
    const tag=input.readUInt16BE(i)
    if(tag===0xffda)return Buffer.concat([...parts,input.subarray(i)])
    const length=input.readUInt16BE(i+2)
    const end=i+2+length
    assert.ok(tag>=0xff00&&length>=2&&end<=input.length)
    if(tag!==0xfffe||!input.toString('ascii',i+4,end).startsWith('Blender:File:'))parts.push(input.subarray(i,end))
    i=end
  }
  throw Error('Missing JPEG scan')
}
async function prepare(source,catalog){
  const queue=[...pics]
  let imageSource,done=0
  const index=[]
  const partial=argsFlag('--partial')>0
  await mkdir(dir,{recursive:true})
  if(catalog)await mkdir(catalog,{recursive:true})
  async function worker(){
    while(queue.length){
      const [mode,id]=queue.shift()
      const file=srcPath(mode,id)
      const src=join(source,mode==='pano'?'pano/P-'+id+'.jpg':file)
      if(partial&&!existsSync(src))continue
      const data=JSON.parse(await readFile(join(source,mode,(mode==='pano'?'P-':'')+id+'.json')))
      assert.equal(data.view,id)
      assert.equal(data.panorama,mode==='pano')
      assert.equal(data.engine,'CYCLES')
      assert.equal(data.weather,mode==='night'||mode==='snow'?mode:
        (mode==='dusk'||mode==='pano'&&conf.panoramaDusk.includes(id))?'dusk':'original')
      assert.equal(data.format,mode==='hero'?'PNG':'JPEG')
      assert.equal((await stat(src)).size,data.size)
      const original=await readFile(src)
      assert.equal(sha(original),data.sha256)
      imageSource??=data.source
      assert.equal(data.source,imageSource,'Mixed model sources in gallery')
      if(mode==='pano')assert.ok(data.width>=4096&&data.height*2===data.width)
      else if(mode==='hero')assert.ok(data.width>=3840)
      else assert.ok(data.width===3840&&data.height===2160)
      const image=catalog?removeRenderPath(original,data.format):original
      index.push({...data,path:file,size:image.byteLength,sha256:sha(image)})
      const preview=join(dir,mode,id+(mode==='pano'?'.jpg':'.webp'))
      const thumb='thumb/'+id+'.webp'
      if(argsFlag('--keep')<0||!existsSync(preview)){
        await encode(src,preview,websize(mode==='pano'?4096:mode==='hero'?2432:1920,-2),mode==='hero'?89:83)
      }
      if(mode==='day'||mode==='hero'){
        await encode(src,join(dir,thumb),'scale=288:162:force_original_aspect_ratio=increase,crop=288:162',79)
        if(catalog){
          await mkdir(join(catalog,'thumb'),{recursive:true})
          await copyFile(join(dir,thumb),join(catalog,thumb))
        }
      }
      if(catalog){
        await mkdir(join(catalog,mode),{recursive:true})
        await writeFile(join(catalog,file),image)
      }
      if(++done%10===0)console.log('Verified',done,'/',pics.length)
    }
  }
  await Promise.all([worker(),worker(),worker()])
  if(!partial)assert.equal(index.length,pics.length)
  index.sort((a,b)=>a.path.localeCompare(b.path,'en'))
  if(catalog&&!partial){
    await writeFile(join(catalog,'renders.json'),JSON.stringify(index,null,2)+'\n')
    await html(catalog,true)
    await panoramas(join(catalog,'pano'),join(catalog,'360.html'),{embedded:true,back:'index.html'})
  }
  console.log('Finished',index.length,'renders from',imageSource)
}
async function html(out,offline){
  await mkdir(out,{recursive:true})
  const config=JSON.stringify({shots,offline,photoCount:names.length})
  const page=(await readFile(join(root,'src/exhibition.html'),'utf8')).replace('/*DATA*/{}',()=>config)
  await writeFile(join(out,'index.html'),page)
}
export async function exhibition(out){
  await html(out,false)
  for(const name of webfiles){
    const target=join(out,name)
    await mkdir(dirname(target),{recursive:true})
    await copyFile(join(dir,name),target)
  }
  await panoramas(join(dir,'pano'),join(out,'360.html'),{embedded:false,back:'index.html'})
  return ['index.html','360.html',...webfiles]
}
export const exhibitionFiles=['index.html','360.html',...webfiles]
if(process.argv[1]===fileURLToPath(import.meta.url)){
  if(argsFlag('--prepare')>0){
    const input=resolve(process.argv[argsFlag('--prepare')+1])
    const out=argsFlag('--archive')>0?resolve(process.argv[argsFlag('--archive')+1]):null
    await prepare(input,out)
  }else if(argsFlag('--preview')>0){
    await html(resolve(process.argv[argsFlag('--preview')+1]),argsFlag('--local')>0)
  }else await exhibition(join(root,'dist/gallery'))
}
