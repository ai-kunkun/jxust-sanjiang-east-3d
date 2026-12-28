import test from 'node:test'
import assert from 'node:assert/strict'
import {open,readFile} from 'node:fs/promises'
import {catalogue,cinemaFiles} from '../scripts/cinema.mjs'
import lineup from '../data/films.json' with {type:'json'}
import routes from '../data/routes.json' with {type:'json'}

test('Films cover the same clocks as the V08 aerial and both coasters',()=>{
 assert.deepEqual(lineup.map(item=>item.id),['flight','ride','lake'])
 const lengths=[60,routes.main.seconds,routes.lake.seconds]
 for(const [i,movie] of lineup.entries()){
   assert.equal(movie.length,lengths[i])
   assert.equal(movie.chapters[0][0],0)
   assert.ok(movie.chapters.every(([t,name],j,sequence)=>t<movie.length&&(!j||t>sequence[j-1][0])&&name.length>0))
   assert.equal(movie.live,['#flight','#ride','?line=lake#ride'][i])
 }
 assert.equal(lineup.reduce((n,m)=>n+m.length*30,0),7050)
 assert.equal(lineup.reduce((n,m)=>n+m.chapters.length,0),22)
})
test('Film catalogue, posters and both bitrates match their source manifests',async()=>{
 const movies=await catalogue()
 assert.equal(movies.length,3)
 assert.equal(cinemaFiles.length,32)
 assert.equal(new Set(cinemaFiles).size,cinemaFiles.length)
 for(const file of cinemaFiles.slice(1)){
    const handle=await open('assets/films/'+file)
    try{
      const buf=Buffer.alloc(12)
      const {bytesRead}=await handle.read(buf)
      assert.equal(bytesRead,12)
      if(file.endsWith('.webp'))assert.equal(buf.subarray(8).toString(),'WEBP')
      if(file.endsWith('.mp4'))assert.equal(buf.subarray(4,8).toString(),'ftyp')
      if(file.endsWith('.webm'))assert.equal(buf.subarray(0,4).toString('hex'),'1a45dfa3')
    }finally{await handle.close()}
 }
 for(const movie of movies){
   const metadata=JSON.parse(await readFile('assets/films/'+movie.id+'.json','utf8'))
   assert.ok(movie.webm<movie.mp4&&movie.mp4<50*1024*1024&&movie.uhd>movie.mp4)
   assert.deepEqual([metadata.webm.video,metadata.webm.audio],['vp9','opus'])
   assert.deepEqual([metadata.mp4.video,metadata.mp4.audio],['h264','aac'])
   assert.match(metadata.master.sha256,/^[a-f0-9]{64}$/)
   const original=JSON.parse(await readFile('docs/films/'+movie.master.replace('.mp4','.json'),'utf8'))
   assert.equal(original.route,movie.id)
   assert.equal(original.sha256,metadata.master.sha256)
   assert.equal(original.bytes,movie.uhd)
   assert.equal(original.frames,metadata.frames)
   assert.equal(original.fps,30)
   assert.equal(original.unique_file_hashes,original.frames)
   assert.deepEqual(original.adjacent_file_duplicates,[])
   assert.deepEqual([original.width,original.height],[3840,2160])
   assert.equal(original.duration,movie.length)
   const video=original.streams.find(t=>t.codec_type==='video')
   const audio=original.streams.find(t=>t.codec_type==='audio')
   assert.equal(+video.nb_frames,original.frames)
   assert.equal(video.codec_name,'h264')
   assert.equal(audio.codec_name,'aac')
   assert.ok(Math.abs(+audio.duration-movie.length)<.07)
   if(movie.id==='flight')assert.deepEqual(original.camera_changes.map(m=>(m.frame-1)/30),movie.chapters.map(([s])=>s))
 }
})
test('The WebGL page and the still gallery never include film bytes in their preload lists',async()=>{
 for(const name of ['index.html','exhibition.html','worker.js']){
   const src=await readFile('src/'+name,'utf8')
   assert.doesNotMatch(src,/\.(webm|mp4)\b/)
 }
 const cinema=await readFile('src/films.html','utf8')
 const video=cinema.match(/<video\b[^>]+>/)[0]
 assert.match(video,/preload="none"/)
 assert.ok(!/\bsrc=/.test(video))
 assert.ok(!/<source\b/.test(cinema))
})
