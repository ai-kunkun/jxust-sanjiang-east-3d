import { build } from 'esbuild'
import { exhibition } from './exhibition.mjs'
import { cinema } from './cinema.mjs'
import { mkdir,readFile,writeFile,copyFile,readdir,unlink } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { dirname,resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
process.chdir(resolve(dirname(fileURLToPath(import.meta.url)),'..'))
const offline=process.argv.includes('--offline')
const root=offline?'offline':'dist'
const detailFiles=['atelier.bin','survey.bin','nursery.bin','canopy.webp','materials.webp','inscription.webp','shade.webp']
const baseFiles=['plants.bin','east.bin','ground.webp']
const assets=['cumulus.webp','noise.png',...baseFiles,...detailFiles,'four-seasons.mp3']
const types={'webp':'image/webp','png':'image/png','bin':'application/octet-stream','mp3':'audio/mpeg'}
const css=(await build({entryPoints:['src/style.css'],bundle:true,minify:true,write:false})).outputFiles[0].text
const js=(await build({entryPoints:['src/main.js'],bundle:true,minify:true,write:false,format:'iife',target:'es2021',legalComments:'inline'})).outputFiles[0].text
const notices=['LICENSE','node_modules/three/LICENSE','node_modules/fflate/LICENSE','models/fonts/OFL.txt']
const legal=['Map data © OpenStreetMap contributors, ODbL 1.0 · https://www.openstreetmap.org/copyright · https://opendatacommons.org/licenses/odbl/1-0/']
legal.push('East Garden V08 · 建筑与镜头由项目方提供。精细版含 Poly Haven 的 CC0 树木和地表材质衍生数据。\nhttps://polyhaven.com/license\nhttps://github.com/ai-kunkun/jxust-sanjiang-east-3d/blob/main/SOURCES.md')
for(const name of notices)legal.push(name+'\n'+await readFile(name,'utf8'))
const doc=(await readFile('src/index.html','utf8')).replace('__LEGAL__',()=>legal.join('\n\n').replaceAll('&','&amp;').replaceAll('<','&lt;'))
await mkdir(root,{recursive:true})
const files={}
if(!offline){
 await mkdir('dist/assets',{recursive:true})
 await mkdir('dist/coaster',{recursive:true})
 await mkdir('dist/detail',{recursive:true})
 await writeFile('dist/.nojekyll','')
}
for(const file of assets){
 const data=await readFile('assets/'+file)
 if(offline)files[file]='data:'+types[file.split('.').pop()]+';base64,'+data.toString('base64')
 else {
   const fingerprint=createHash('sha256').update(data).digest('hex').slice(0,9)
   files[file]='assets/'+fingerprint+'-'+file
   await copyFile('assets/'+file,'dist/'+files[file])
 }
}
let bundlePath
if(!offline){
 const hash=createHash('sha256').update(js).digest('hex').slice(0,9)
 bundlePath='assets/'+hash+'-campus.js'
 await writeFile('dist/'+bundlePath,js)
 // Remove stale generated fingerprints only, without touching user files.
 for(const name of await readdir('dist/assets')){
    if(/^[0-9a-f]{9}-/.test(name)&&[...assets,'campus.js'].includes(name.slice(10))&&![...Object.values(files),bundlePath].includes('assets/'+name))await unlink('dist/assets/'+name)
 }
 await mkdir('dist/legal',{recursive:true})
 for(const [src,dst] of [['LICENSE','license.txt'],['node_modules/three/LICENSE','three.txt'],['node_modules/fflate/LICENSE','fflate.txt'],['models/fonts/OFL.txt','font.txt']])
   await copyFile(src,'dist/legal/'+dst)
}
let revision='local'
if(!offline){
 const source=await readFile('src/worker.js','utf8')
 const assets=[...Object.values(files),bundlePath]
 revision=createHash('sha256').update(source+doc+css+JSON.stringify(assets)).digest('hex').slice(0,14)
 await writeFile('dist/sw.js',source.replace('__REVISION__',JSON.stringify(revision)).replace('__ASSETS__',JSON.stringify(assets)).replace('__DETAIL__',JSON.stringify(detailFiles.map(k=>files[k]))).replace('__BASE__',JSON.stringify(baseFiles.map(k=>files[k]))))
}
for (const name of ['east','coaster','detail']){
  const ride=name==='coaster',detail=name==='detail'
  const prefix=(ride||detail)&&!offline?'../':''
  const urls=Object.fromEntries(Object.entries(files).filter(([key])=>!(detail?baseFiles:detailFiles).includes(key)).map(([key,path])=>[key,prefix+path]))
  const config=JSON.stringify({ride,detail,offline,revision,urls})
  const prepared=offline?doc:doc.replace('</head>',[
    '<link rel="preload" as="fetch" href="'+urls[detail?'atelier.bin':'east.bin']+'" crossorigin>',
    detail?'<link rel="preload" as="fetch" href="'+urls['survey.bin']+'" crossorigin>':'',
    '<link rel="preload" as="fetch" href="'+urls[detail?'nursery.bin':'plants.bin']+'" crossorigin>',
    ...detailFiles.filter(k=>detail&&k.endsWith('.webp')).map(k=>'<link rel="preload" as="image" href="'+urls[k]+'" crossorigin>'),
    !detail?'<link rel="preload" as="image" href="'+urls['ground.webp']+'" crossorigin>':'',
    '<link rel="preload" as="image" href="'+urls['cumulus.webp']+'" crossorigin>',
    '<link rel="preload" as="image" href="'+urls['noise.png']+'" crossorigin>',
    '<link rel="preload" as="script" href="'+prefix+bundlePath+'">',
    '</head>'].join('\n')).replace('<script>/*__APP__*/</script>','<script src="'+prefix+bundlePath+'"></script>')
  const html=prepared.replace('/*__BOOT__*/',()=>('window.CAMPUS='+config+';'))
    .replace('/*__STYLE__*/',()=>css)
    .replace('/*__APP__*/',()=>js.replace(/<\/script/gi,'<\\/script'))
    .replace('<title>江理漫游','<title>'+(detail?'东园精细版 · 江理漫游':ride?'四季过山车 · 江理漫游':'江理漫游'))
    .replaceAll('__GALLERY_URL__',offline?'https://ai-kunkun.github.io/jxust-sanjiang-east-3d/gallery/':prefix+'gallery/')
    .replaceAll('__GALLERY_LINK__',offline?'影集（联网）':'东园影集')
    .replaceAll('__GALLERY_HIDDEN__',offline?'hidden':'')
    .replaceAll('__FILMS_URL__',offline?'https://ai-kunkun.github.io/jxust-sanjiang-east-3d/films/':prefix+'films/')
    .replaceAll('__FILMS_TEXT__',offline?'放映室（联网）':'进入放映室')
    .replaceAll('__SWITCH_URL__',offline?(detail?'east.html':'detail.html'):(detail?'../':prefix+'detail/'))
    .replaceAll('__SWITCH_TEXT__',detail?'轻量版':'精细版')
    .replace('__EDITION__',detail?'精细版 · V08':'轻量版')
  const path=offline?'offline/'+name+'.html':'dist/'+(name==='east'?'':name+'/')+'index.html'
  await writeFile(path,html)
  console.log(path,Buffer.byteLength(html),'bytes')
}
if(!offline){
 await exhibition('dist/gallery')
 const selected=process.argv.filter(key=>key.startsWith('--film=')).map(key=>key.slice(7))
 await cinema('dist/films',selected.length?selected:undefined)
}
