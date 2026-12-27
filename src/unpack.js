import {gunzipSync} from 'fflate'

// This decoder is paired with models/transport.py. It only handles our own
// generator's format: independent primitive buffers, flat normals and no stride.
export function unpackModel(input){
  const a=input[0]===31?gunzipSync(input):input
  if(a[0]===0x67&&a[1]===0x6c)return a
  const little=new DataView(a.buffer,a.byteOffset,a.byteLength)
  if(little.getUint32(0,false)!==0x4a584531)throw Error('模型数据格式不匹配')
  const size=little.getUint32(12,true)
  const jlen=little.getUint32(16,true)
  const base=28+jlen
  if(size>128*1024*1024||base>size||base+4>a.length)throw Error('模型头部不完整')
  const glb=new Uint8Array(size)
  glb.set(a.subarray(4,base+4))
  const doc=JSON.parse(new TextDecoder().decode(a.subarray(24,24+jlen)))
  let cursor=base+4
  function readDelta(){
    let b=a[cursor++],u=b&127
    if(b<128)return (u>>>1)^-(u&1)
    let bit=7
    do{
       if(cursor>=a.length||bit>28)throw Error('模型数据不完整')
       b=a[cursor++]
       u|=(b&127)<<bit
       bit+=7
    }while(b>=128)
    return (u>>>1)^-(u&1)
  }
  function view(i,stride){
    const acc=doc.accessors[i],segment=doc.bufferViews[acc.bufferView]
    const type=acc.componentType===5126?Float32Array:acc.componentType===5123?Uint16Array:Uint32Array
    return new type(glb.buffer,base+segment.byteOffset,acc.count*stride)
  }
  const rounded=n=>(Math.floor(n*1e6+.5)|0)/1e6
  for(const {indices,attributes} of doc.meshes[0].primitives){
    const ids=view(indices,1),p=view(attributes.POSITION,3),normal=view(attributes.NORMAL,3)
    let value=0
    for(let i=0;i<ids.length;i++)ids[i]=value+=readDelta()
    value=0
    for(let h=0;h<3;h++)for(let i=h;i<p.length;i+=3)p[i]=(value+=readDelta())/10000
    for(let j=0;j<ids.length;j+=3){
       const i=ids[j]*3,k=ids[j+1]*3,t=ids[j+2]*3
       const ax=p[k]-p[i],ay=p[k+1]-p[i+1],az=p[k+2]-p[i+2]
       const bx=p[t]-p[i],by=p[t+1]-p[i+1],bz=p[t+2]-p[i+2]
       const x=ay*bz-az*by,y=az*bx-ax*bz,z=ax*by-ay*bx
       const length=Math.max(1e-20,Math.sqrt(x*x+y*y+z*z))
       normal[i]=normal[k]=normal[t]=rounded(x/length)
       normal[i+1]=normal[k+1]=normal[t+1]=rounded(y/length)
       normal[i+2]=normal[k+2]=normal[t+2]=rounded(z/length)
    }
  }
  if(cursor!==a.length)throw Error('模型数据校验失败')
  return glb
}
