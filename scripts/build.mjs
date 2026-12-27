import { build } from 'esbuild'
import { mkdir,readFile,writeFile,copyFile,readdir,unlink } from 'node:fs/promises'
import { createHash } from 'node:crypto'
import { dirname,resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
process.chdir(resolve(dirname(fileURLToPath(import.meta.url)),'..'))
const offline=process.argv.includes('--offline')
const root=offline?'offline':'dist'
const assets=['ground.webp','cumulus.webp','noise.png','plants.bin','east.bin','four-seasons.mp3']
const types={'webp':'image/webp','png':'image/png','bin':'application/octet-stream','mp3':'audio/mpeg'}
const css=(await build({entryPoints:['src/style.css'],bundle:true,minify:true,write:false})).outputFiles[0].text
const js=(await build({entryPoints:['src/main.js'],bundle:true,minify:true,write:false,format:'iife',target:'es2021',legalComments:'inline'})).outputFiles[0].text
const notices=['LICENSE','node_modules/three/LICENSE','node_modules/fflate/LICENSE','models/fonts/OFL.txt']
const legal=['Map data © OpenStreetMap contributors, ODbL 1.0 · https://www.openstreetmap.org/copyright · https://opendatacommons.org/licenses/odbl/1-0/']
for(const name of notices)legal.push(name+'\n'+await readFile(name,'utf8'))
const doc=(await readFile('src/index.html','utf8')).replace('__LEGAL__',()=>legal.join('\n\n').replaceAll('&','&amp;').replaceAll('<','&lt;'))
await mkdir(root,{recursive:true})
const files={}
if(!offline){
 await mkdir('dist/assets',{recursive:true})
 await mkdir('dist/coaster',{recursive:true})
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
 await writeFile('dist/sw.js',source.replace('__REVISION__',JSON.stringify(revision)).replace('__ASSETS__',JSON.stringify(assets)))
}
for (const ride of [false,true]){
  const prefix=ride&&!offline?'../':''
  const urls=Object.fromEntries(Object.entries(files).map(([key,path])=>[key,prefix+path]))
  const config=JSON.stringify({ride,offline,revision,urls})
  const prepared=offline?doc:doc.replace('</head>',[
    '<link rel="preload" as="fetch" href="'+urls['east.bin']+'" crossorigin>',
    '<link rel="preload" as="fetch" href="'+urls['plants.bin']+'" crossorigin>',
    '<link rel="preload" as="image" href="'+urls['ground.webp']+'" crossorigin>',
    '<link rel="preload" as="image" href="'+urls['cumulus.webp']+'" crossorigin>',
    '<link rel="preload" as="image" href="'+urls['noise.png']+'" crossorigin>',
    '<link rel="preload" as="script" href="'+prefix+bundlePath+'">',
    '</head>'].join('\n')).replace('<script>/*__APP__*/</script>','<script src="'+prefix+bundlePath+'"></script>')
  const html=prepared.replace('/*__BOOT__*/',()=>('window.CAMPUS='+config+';'))
    .replace('/*__STYLE__*/',()=>css)
    .replace('/*__APP__*/',()=>js.replace(/<\/script/gi,'<\\/script'))
    .replace('<title>江理漫游','<title>'+(ride?'四季过山车 · 江理漫游':'江理漫游'))
  const path=offline?'offline/'+(ride?'coaster':'east')+'.html':'dist/'+(ride?'coaster/':'')+'index.html'
  await writeFile(path,html)
  console.log(path,Buffer.byteLength(html),'bytes')
}
