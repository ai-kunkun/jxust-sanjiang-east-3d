// Web transcodes are prepared offline. This build step copies verified media only.
import {createHash} from 'node:crypto'
import {createReadStream} from 'node:fs'
import {copyFile,mkdir,readFile,writeFile} from 'node:fs/promises'
import {fileURLToPath} from 'node:url'
import {dirname,join,resolve} from 'node:path'
import assert from 'node:assert/strict'

const root=resolve(dirname(fileURLToPath(import.meta.url)),'..')
const media=join(root,'assets/films')
const registry=JSON.parse(await readFile(join(root,'data/films.json'),'utf8'))
const suffixes=['mp4','webm','webp']
const still=(id,i)=>id+'-'+String(i).padStart(2,'0')+'.webp'
const filenames=({id,chapters})=>[...suffixes.map(ext=>id+'.'+ext),...chapters.map((_,i)=>still(id,i))]
export const cinemaFiles=['index.html',...registry.flatMap(filenames)]

async function verify(path,metadata){
 const h=createHash('sha256')
 let bytes=0
 for await(const chunk of createReadStream(path)){h.update(chunk);bytes+=chunk.length}
 assert.equal(bytes,metadata.bytes,path+' size')
 assert.equal(h.digest('hex'),metadata.sha256,path+' digest')
}

export async function catalogue(ids=registry.map(f=>f.id)){
 const films=[]
 for(const id of ids){
   const item=registry.find(f=>f.id===id)
   assert.ok(item,'Unknown film '+id)
   const meta=JSON.parse(await readFile(join(media,id+'.json'),'utf8'))
   assert.equal(meta.route,id)
   assert.equal(meta.frames,item.length*30)
   assert.equal(meta.seconds,item.length)
   assert.equal(meta.master.file,'JXUST-'+id[0].toUpperCase()+id.slice(1)+'-4K.mp4')
   assert.equal(meta.mp4.height,1080)
   assert.equal(meta.webm.height,540)
   for(const ext of suffixes)await verify(join(media,id+'.'+ext),ext==='webp'?meta.poster:meta[ext])
   assert.equal(meta.stills.length,item.chapters.length)
   for(const [i,[time]] of item.chapters.entries()){
     assert.equal(meta.stills[i].time,time)
     await verify(join(media,still(id,i)),meta.stills[i])
   }
   films.push({...item,master:meta.master.file,uhd:meta.master.bytes,mp4:meta.mp4.bytes,webm:meta.webm.bytes})
 }
 assert.ok(films.length)
 return films
}

// A small file:// player. All chapter images are inlined, while the user
// keeps the optional UHD movies in the same folder or chooses them locally.
export async function portableCinema(file,ids,desk=false){
 const films=await catalogue(ids)
 const images={}
 for(const name of films.flatMap(filenames).filter(name=>name.endsWith('.webp'))){
   images[name]='data:image/webp;base64,'+(await readFile(join(media,name))).toString('base64')
 }
 const local={desk,images,home:desk?'打开东园.html':'index.html',tour:desk?'jxust-east/offline/detail.html':'detail.html'}
 const template=await readFile(join(root,'src/films.html'),'utf8')
 const html=template.replace('/*FILMS*/[]',()=>JSON.stringify(films).replaceAll('<','\\u003c'))
   .replace('/*LOCAL*/null',()=>JSON.stringify(local).replaceAll('<','\\u003c'))
 await mkdir(dirname(file),{recursive:true})
 await writeFile(file,html)
}

export async function cinema(out,ids){
 const films=await catalogue(ids)
 await mkdir(out,{recursive:true})
 const template=await readFile(join(root,'src/films.html'),'utf8')
 const html=template.replace('/*FILMS*/[]',()=>JSON.stringify(films).replaceAll('<','\\u003c'))
 for(const name of films.flatMap(filenames))await copyFile(join(media,name),join(out,name))
 await writeFile(join(out,'index.html'),html)
 return films
}
