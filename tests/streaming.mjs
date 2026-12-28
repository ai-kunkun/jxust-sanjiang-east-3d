// Compare random-access responses to the packaged movies without media decoding.
import {open} from 'node:fs/promises'
import {strict as assert} from 'node:assert'
import films from '../data/films.json' with {type:'json'}

const sandbox=!process.env.TOUR_URL
process.env.PORT='0'
const server=sandbox?(await import('../scripts/serve.mjs')).server:null
if(server&&!server.listening)await new Promise(resolve=>server.once('listening',resolve))
const url=process.env.TOUR_URL||'http://127.0.0.1:'+server.address().port+'/jxust-sanjiang-east-3d/'
const clips=process.env.FILM_PREVIEW?films.filter(f=>f.id===process.env.FILM_PREVIEW):films
try{
 for(const film of clips)for(const ext of ['webm','mp4']){
    const file=film.id+'.'+ext,path='films/'+file
    const checked=await open('dist/'+path,'r')
    try{
       const {size}=await checked.stat()
       const pos=Math.floor(size*.7)
       const pieces=[['0-63',0,64],[pos+'-'+(pos+127),pos,128],['-32',size-32,32],[(size-41)+'-',size-41,41]]
       for(const [range,start,n] of pieces){
         const res=await fetch(url+path,{headers:{Range:'bytes='+range,'Accept-Encoding':'identity'}})
         if(res.status!==206){await res.body?.cancel();throw Error(file+' '+range+' HTTP '+res.status)}
         assert.equal(res.headers.get('content-range'),'bytes '+start+'-'+(start+n-1)+'/'+size)
         assert.equal(res.headers.get('content-type').split(';')[0],'video/'+ext)
         const {buffer}=await checked.read(Buffer.alloc(n),0,n,start)
         assert.ok(buffer.equals(Buffer.from(await res.arrayBuffer())),file+' '+range)
       }
       if(sandbox){
         const bad=await fetch(url+path,{headers:{Range:'bytes='+size+'-'}})
         assert.equal(bad.status,416)
         assert.equal(bad.headers.get('content-range'),'bytes */'+size)
         const head=await fetch(url+path,{method:'HEAD'})
         assert.equal(head.status,200)
         assert.equal(+head.headers.get('content-length'),size)
         assert.equal(head.body,null)
       }
       console.log('PASS',file,size,'start, middle, suffix, final bytes')
    }finally{await checked.close()}
 }
}finally{if(server)server.close()}
