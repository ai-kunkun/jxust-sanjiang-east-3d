import http from 'node:http'
import fs from 'node:fs'
import {resolve,extname,sep} from 'node:path'
const root=resolve('dist')
const types={'.js':'text/javascript','.html':'text/html; charset=utf-8','.json':'application/json','.bin':'application/octet-stream','.png':'image/png','.webp':'image/webp','.jpg':'image/jpeg','.mp3':'audio/mpeg','.css':'text/css','.txt':'text/plain'}
const port=Number(process.env.PORT||4180)
export const server=http.createServer((req,res)=>{
 try {
  let path=decodeURIComponent(new URL(req.url,'http://localhost').pathname)
  if(path.endsWith('/jxust-sanjiang-east-3d')||path.endsWith('/coaster')||path.endsWith('/detail')||path.endsWith('/gallery')){
    res.writeHead(301,{location:path+'/'});res.end();return
  }
  path=path.replace(/^\/jxust-sanjiang-east-3d\//,'/')
  if(path.endsWith('/'))path+='index.html'
  const name=resolve(root,'.'+path)
  if(!name.startsWith(root+sep)||!fs.statSync(name).isFile())throw Error()
  const length=fs.statSync(name).size,range=req.headers.range?.match(/bytes=(\d+)-(\d*)/)
  const headers={'Content-Type':types[extname(name)]||'application/octet-stream','Cache-Control':/\/[\da-f]{9}-/.test(path)?'public, max-age=31536000, immutable':'no-cache','Accept-Ranges':'bytes'}
  if(range){
    const start=Number(range[1]),end=range[2]?Math.min(Number(range[2]),length-1):length-1
    if(start>end||start>=length){res.writeHead(416);res.end();return}
    res.writeHead(206,{...headers,'Content-Length':end-start+1,'Content-Range':'bytes '+start+'-'+end+'/'+length})
    fs.createReadStream(name,{start,end}).pipe(res)
  }else{
    res.writeHead(200,{...headers,'Content-Length':length})
    fs.createReadStream(name).pipe(res)
  }
 }catch{res.writeHead(404);res.end('Not found')}
}).listen(port,'127.0.0.1',()=>console.log('http://127.0.0.1:'+server.address().port+'/'))
