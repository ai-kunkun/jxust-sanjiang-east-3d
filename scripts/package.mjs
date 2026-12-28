// npm run package. Only known public build outputs can enter the archives.
import {mkdir,readFile,writeFile,readdir,copyFile} from 'node:fs/promises'
import {join,resolve,dirname} from 'node:path'
import {fileURLToPath} from 'node:url'
import {zipSync,unzipSync} from 'fflate'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {exhibitionFiles} from './exhibition.mjs'
import {cinemaFiles,portableCinema} from './cinema.mjs'

const root=resolve(dirname(fileURLToPath(import.meta.url)),'..')
process.chdir(root)
const dir=resolve(process.env.OUT||'.tmp/release')
await mkdir(dir,{recursive:true})
await copyFile('src/offline-index.html','offline/index.html')
await portableCinema('offline/films.html')
await copyFile('docs/lakeside.jpg','offline/lakeside.jpg')
async function pack(name,folder,files){
  const zip={}
  for(const file of files){
    const bytes=await readFile(join(folder,file))
    const level=/\.(jpg|js|html|txt)$/.test(file)?7:0
    zip[file]=[bytes,{level,mtime:new Date(2026,11,28)}]
  }
  const bytes=zipSync(zip)
  const reopened=unzipSync(bytes)
  assert.deepEqual(Object.keys(reopened).sort(),[...files].sort())
  for(const [key,[buf]] of Object.entries(zip))assert.ok(buf.equals(reopened[key]))
  const path=join(dir,'JXUST-East-'+name+'.zip')
  await writeFile(path,bytes)
  console.log(createHash('sha256').update(bytes).digest('hex'),path,bytes.length)
}
const assets=(await readdir('dist/assets')).filter(p=>/^[0-9a-f]{9}-[a-z0-9-]+\.(js|mp3|png|webp|bin)$/.test(p)).sort()
const headers=await Promise.all(['index.html','detail/index.html','coaster/index.html','sw.js'].map(f=>readFile('dist/'+f,'utf8')))
const refs=[...new Set(headers.join('\n').match(/[0-9a-f]{9}-[a-z0-9-]+\.(js|mp3|png|webp|bin)/g))].sort()
assert.deepEqual(refs,assets)
await pack('Offline','offline',['index.html','lakeside.jpg','detail.html','east.html','coaster.html','films.html'])
await pack('Website','dist',['index.html','detail/index.html','coaster/index.html','sw.js','.nojekyll',
 ...cinemaFiles.map(file=>'films/'+file),...exhibitionFiles.map(file=>'gallery/'+file),...assets.map(file=>'assets/'+file),...['license','font','three','fflate'].map(name=>'legal/'+name+'.txt')])
