/* Offline fallback for this project path only. Filled at build time. */
const revision="5fa319a5aefbec"
const assets=["assets/3f789ce48-cumulus.webp","assets/bf7a58a19-noise.png","assets/e2820f629-plants.bin","assets/02eb11b4d-east.bin","assets/12f9064ce-ground.webp","assets/ec6a08078-atelier.bin","assets/c9f4e3533-survey.bin","assets/888ce2bcf-nursery.bin","assets/e855ce0cb-canopy.webp","assets/987f2dbf6-materials.webp","assets/47267bf48-inscription.webp","assets/d5601b178-shade.webp","assets/5f1477c2e-four-seasons.mp3","assets/32b4ff464-campus.js"]
const root=self.registration.scope
const cachePrefix='jxust-east '+root+' '
const cacheKey=cachePrefix+revision
const absolute=p=>new URL(p,root).href
const routes=['','coaster/','detail/']
const audio=absolute(assets.find(name=>name.endsWith('.mp3')))
const detail=["assets/ec6a08078-atelier.bin","assets/c9f4e3533-survey.bin","assets/888ce2bcf-nursery.bin","assets/e855ce0cb-canopy.webp","assets/987f2dbf6-materials.webp","assets/47267bf48-inscription.webp","assets/d5601b178-shade.webp"].map(absolute)
const base=["assets/e2820f629-plants.bin","assets/02eb11b4d-east.bin","assets/12f9064ce-ground.webp"].map(absolute)
const optional=[...base,...detail]
const preload=assets.filter(name=>!name.endsWith('.mp3')&&!optional.includes(absolute(name))).map(absolute)
const indexURL=url=>{
  if(url.origin!==self.location.origin)return
  const key=url.origin+url.pathname
  return routes.map(absolute).find(path=>key===path||key===path+'index.html')
}
async function install(){
 const cache=await caches.open(cacheKey)
 const previous=(await caches.keys()).filter(n=>n.startsWith(cachePrefix)&&n!==cacheKey)
 const required=async path=>{
    let response
    const isHTML=routes.map(absolute).includes(path)
    if(!isHTML){
      // A content hash in the URL makes an older response safe to reuse.
      for(const name of previous){
        response=await (await caches.open(name)).match(path)
        if(response)break
      }
    }
    response=response||await fetch(path,{cache:isHTML?'no-cache':'force-cache',credentials:'same-origin'})
    if(response.status!==200)throw new Error('Unavailable '+path)
    if(isHTML&&!(await response.clone().text()).includes('"revision":"'+revision+'"'))throw new Error('Waiting for consistent release')
    await cache.put(path,response)
 }
 // Only the shared entry points and rendering resources are always needed.
 // Complete the chosen model on activation. Never preload the other edition.
 try{
   await Promise.all(routes.map(p=>required(absolute(p))))
   await Promise.all(preload.map(required))
   for(const path of [audio,...optional])for(const name of previous){
      const prior=await (await caches.open(name)).match(path)
      if(prior){await cache.put(path,prior);break}
   }
   await self.skipWaiting()
 }catch(e){await caches.delete(cacheKey);throw e}
}
self.addEventListener('install',e=>e.waitUntil(install()))
self.addEventListener('activate',e=>e.waitUntil((async()=>{
  const names=(await caches.keys()).filter(name=>name.startsWith(cachePrefix)&&name!==cacheKey)
  // Retain one previous release in case another tab is still using it.
  await Promise.all(names.slice(0,-1).map(name=>caches.delete(name)))
  await self.clients.claim()
})()))
self.addEventListener('message',event=>{
 if(['version','detail'].includes(event.data)&&event.ports[0])event.waitUntil((async()=>{
    try{
      const cache=await caches.open(cacheKey)
      for(const path of (event.data==='detail'?detail:base))if(!await cache.match(path)){
        const res=await fetch(path,{cache:'force-cache'})
        if(res.status!==200)throw Error('offline')
        await cache.put(path,res)
      }
      event.ports[0].postMessage(revision)
    }catch{event.ports[0].postMessage('unavailable')}
 })())
})
async function navigation(request,path){
 const controller=new AbortController()
 const timeout=setTimeout(()=>controller.abort(),4100)
 try {
    const response=await fetch(request,{signal:controller.signal})
    if(response.ok||![408,429,500,502,503,504].includes(response.status))return response
    const cached=await (await caches.open(cacheKey)).match(path)
    return cached||response
 }catch(error){
    const cached=await (await caches.open(cacheKey)).match(path)
    if(cached)return cached
    throw error
 }finally{clearTimeout(timeout)}
}
async function soundtrack(request){
 const cache=await caches.open(cacheKey)
 let full=await cache.match(audio)
 if(!full){
    full=await fetch(audio)
    if(full.status!==200)return full
    try{await cache.put(audio,full.clone())}catch{}
 }
 const range=request.headers.get('range')
 if(!range)return full
 const m=/^bytes=(\d*)-(\d*)$/.exec(range)
 if(!m)return fetch(request)
 const data=await full.arrayBuffer()
 const n=data.byteLength
 const start=m[1]?Number(m[1]):Math.max(0,n-Number(m[2]))
 const end=m[1]&&m[2]?Math.min(n-1,Number(m[2])):n-1
 if(start>end||start>=n)return new Response(null,{status:416,headers:{'Content-Range':'bytes */'+n}})
 return new Response(data.slice(start,end+1),{status:206,headers:{
   'Content-Range':'bytes '+start+'-'+end+'/'+n,'Content-Length':String(end+1-start),
   'Content-Type':'audio/mpeg','Accept-Ranges':'bytes'
 }})
}
async function resource(request){
 const cache=await caches.open(cacheKey)
 const match=await cache.match(request.url)
 if(match)return match
 const response=await fetch(request)
 if(response.status===200)try{await cache.put(request.url,response.clone())}catch{}
 return response
}
self.addEventListener('fetch',event=>{
 const request=event.request
 if(request.method!=='GET')return
 const path=indexURL(new URL(request.url))
 if(request.mode==='navigate'&&path)event.respondWith(navigation(request,path))
 else if(request.url===audio)event.respondWith(soundtrack(request))
 else if(preload.includes(request.url)||optional.includes(request.url))event.respondWith(resource(request))
})

