import http from 'node:http'
import fs from 'node:fs'
import {resolve,extname,sep} from 'node:path'
const root=resolve('dist')
const types={'.js':'text/javascript','.html':'text/html; charset=utf-8','.json':'application/json','.bin':'application/octet-stream','.png':'image/png','.webp':'image/webp','.jpg':'image/jpeg','.mp3':'audio/mpeg','.mp4':'video/mp4','.webm':'video/webm','.css':'text/css','.txt':'text/plain'}
const port=Number(process.env.PORT||4180)
export const server=http.createServer((req,res)=>{
 try {
  if(!['GET','HEAD'].includes(req.method)){
    res.writeHead(405,{Allow:'GET, HEAD'});res.end();return
  }
  const requested=new URL(req.url,'http://localhost')
  let path=decodeURIComponent(requested.pathname)
  if(path.endsWith('/jxust-sanjiang-east-3d')||path.endsWith('/coaster')||path.endsWith('/detail')||path.endsWith('/gallery')||path.endsWith('/films')){
    res.writeHead(301,{location:requested.pathname+'/'+requested.search});res.end();return
  }
  path=path.replace(/^\/jxust-sanjiang-east-3d\//,'/')
  if(path.endsWith('/'))path+='index.html'
  const name=resolve(root,'.'+path)
  if(!name.startsWith(root+sep)||!fs.statSync(name).isFile())throw Error()
  const length=fs.statSync(name).size
  const range=req.method==='GET'&&req.headers.range?.trim().match(/^bytes=(\d*)-(\d*)$/i)
  const headers={'Content-Type':types[extname(name)]||'application/octet-stream','Cache-Control':/\/[\da-f]{9}-/.test(path)?'public, max-age=31536000, immutable':'no-cache','Accept-Ranges':'bytes'}
  let subset
  if(range&&(range[1]||range[2])){
    const start=range[1]?Number(range[1]):Math.max(0,length-Number(range[2]))
    const end=range[1]&&range[2]?Math.min(Number(range[2]),length-1):length-1
    if(!Number.isSafeInteger(start)||start>end||start>=length){
      res.writeHead(416,{'Content-Range':'bytes */'+length});res.end();return
    }
    subset={start,end}
    res.writeHead(206,{...headers,'Content-Length':end-start+1,'Content-Range':'bytes '+start+'-'+end+'/'+length})
  }else res.writeHead(200,{...headers,'Content-Length':length})
  if(req.method==='HEAD'){res.end();return}
  // Browsers cancel a previous range when a viewer scrubs or switches quality.
  const stream=fs.createReadStream(name,subset)
  res.on('close',()=>stream.destroy())
  stream.on('error',err=>res.destroy(err))
  stream.pipe(res)
 }catch{res.writeHead(404);res.end('Not found')}
}).listen(port,'127.0.0.1',()=>console.log('http://127.0.0.1:'+server.address().port+'/'))
