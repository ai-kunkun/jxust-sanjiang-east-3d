// Make a self-contained file:// viewer or use lazy images for the web edition.
import {readFile,writeFile,mkdir} from 'node:fs/promises'
import {execFileSync} from 'node:child_process'
import {resolve,dirname} from 'node:path'
import {fileURLToPath} from 'node:url'

const root=resolve(dirname(fileURLToPath(import.meta.url)),'..')
export async function panoramas(source,target,{embedded=true,back=''}={}){
// Initial yaw, pitch and vertical field of view in degrees.
const scenes=[
  ['A01','图书馆湖畔','余晖',0,5,40],
  ['A05','南阳门','中轴',0,0,48],
  ['D01','冶金广场','印纹',0,3,50],
  ['C05','阅道楼','西门',0,6,52],
  ['E08','拱桥','西岸',0,2,46],
  ['A08','体育馆','西南',0,2,42],
  ['B04','田径场','东侧',0,-22,55],
  ['C07','十栋','内廊',0,4,57],
  ['E14','北侧鸟瞰','向南',0,-24,54]
]
for (const row of scenes) {
  if(!embedded){
    row.push('pano/'+row[0]+'.jpg','thumb/'+row[0]+'.webp')
    continue
  }
  const jpeg=await readFile(resolve(source,row[0]+'.jpg'))
  if(jpeg.readUInt16BE(0)!==0xffd8)throw Error('JPEG expected for '+row[0])
  const preview=execFileSync(process.env.FFMPEG||'ffmpeg',[
    '-hide_banner','-loglevel','error','-threads','1','-i','pipe:0',
    '-vf','crop=iw/4:ih*.263:iw*.375:ih*.39,scale=236:124',
    '-frames:v','1','-c:v','mjpeg','-q:v','4','-f','image2pipe','pipe:1'
  ],{input:jpeg})
  for(const bytes of [jpeg,preview])row.push('data:image/jpeg;base64,'+bytes.toString('base64'))
}
const html=await readFile(resolve(root,'src/panoramas.html'),'utf8')
await mkdir(dirname(target),{recursive:true})
await writeFile(target,html.replace('/*SCENES*/[]',()=>JSON.stringify(scenes)).replace("/*BACK*/''",()=>JSON.stringify(back)))
console.log('Saved',scenes.length,'panoramas to',target)
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
  const source=resolve(process.argv[2]||'.tmp/stills/360')
  const target=resolve(process.argv[3]||'.tmp/panoramas.html')
  await panoramas(source,target)
}
