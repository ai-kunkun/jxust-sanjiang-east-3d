// Keep other Pages projects on the same origin outside this worker's scope.
export function enableOffline(node){
  if(window.CAMPUS.offline){node.textContent='离线单文件 · 含配乐，可直接打开';return}
  node.textContent='未启用网页离线缓存，可下载单文件'
  if(!('serviceWorker' in navigator)||!isSecureContext)return
  const root=new URL(window.CAMPUS.ride||window.CAMPUS.detail?'../':'./',location.href)
  const worker=new URL('sw.js',root)
  const managed=()=>navigator.serviceWorker.controller?.scriptURL===worker.href
  const status=()=>{
    if(!managed())return
    const channel=new MessageChannel()
    channel.port1.onmessage=event=>{
       channel.port1.close()
       if(event.data===window.CAMPUS.revision){
         node.textContent='已缓存场景 · 此浏览器可离线重开'
         node.dataset.ready='true'
       }
    }
    navigator.serviceWorker.controller.postMessage(window.CAMPUS.detail?'detail':'version',[channel.port2])
  }
  navigator.serviceWorker.addEventListener('controllerchange',status)
  status()
  navigator.serviceWorker.register(worker,{scope:root.href,updateViaCache:'none'})
    .then(()=>navigator.serviceWorker.ready).then(status).catch(()=>{})
}
