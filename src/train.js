import * as T from 'three'
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'

export const spacing=2.83,carCount=4

// Each coach has its own moving frame. Bake the small details into a shared
// vertex-coloured mesh so the whole train costs four draws per pass.
export function trainCars(parent,compact){
 const pieces=[]
 const lacquer=0xc6422a,lip=0xef6544,trim=0xfbe3af,body=0x153f49
 const rubber=0x17252c,metal=0xc0cccd,pad=0x285563
 const steps=compact?1:2
 function place(geometry,x,y,z,tone){
    const g=geometry.index?geometry.toNonIndexed():geometry
    g.translate(x,y,z)
    g.deleteAttribute('uv')
    const color=new T.Color(tone),n=g.attributes.position.count
    const values=new Float32Array(n*3)
    for(let i=0;i<n;i++)color.toArray(values,3*i)
    g.setAttribute('color',new T.BufferAttribute(values,3))
    pieces.push(g)
 }
 function block(c,x,y,z,w,h,d,r=.032,rx=0,rz=0){
    const g=new RoundedBoxGeometry(w,h,d,steps,r)
    g.rotateX(rx);g.rotateZ(rz)
    place(g,x,y,z,c)
 }
 function curve(c,r,points){
    const path=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)))
    place(new T.TubeGeometry(path,compact?14:26,r,compact?6:10,false),0,0,0,c)
 }
 // Tub, bogies and padded backrest
 block(body,0,.287,-.215,1.577,.263,2.56,.1)
 block(lacquer,0,.491,-.24,1.746,.394,2.59,.145)
 block(rubber,0,.687,-.18,1.386,.142,1.94,.061)
 block(pad,0,.775,.004,1.219,.175,.94,.084)
 block(body,0,1.083,.615,1.276,.946,.219,.106,.16)
 block(pad,0,1.083,.49,1.144,.799,.197,.084,.16)
 block(rubber,0,1.435,.517,.714,.214,.188,.081,.16)
 block(metal,0,1.276,.789,.494,.047,.013,.006,.16)
 for(const sign of [-1,1]){
    block(lacquer,.754*sign,.72,-.291,.229,.39,2.266,.105)
    block(trim,.871*sign,.609,-.32,.013,.047,2.19,.006)
    block(body,sign*.741,.891,-.163,.167,.132,1.866,.062)
    for(const delta of [-1.028,.653]){
       for(const [radius,c,x] of [[.153,rubber,.68],[.086,metal,.79]]){
          const wheel=new T.CylinderGeometry(radius,radius,.169,12).rotateZ(Math.PI/2)
          place(wheel,sign*x,.237,delta,c)
       }
    }
 }
 // Low fairing and a bent grip. Keep the centre of the track visible.
 block(lacquer,0,.69,-1.197,1.705,.381,.73,.147,.106)
 block(lip,0,.817,-1.122,1.58,.112,.454,.054,.106)
 block(rubber,0,.832,-.923,1.333,.172,.227,.072)
 block(body,0,.898,-.963,.755,.079,.183,.034)
 curve(metal,.026,[[-.646,.824,-1.13],[-.628,.998,-1.161],[-.551,1.039,-1.158],[-.372,1.02,-1.149],[0,1.004,-1.148],[.372,1.02,-1.149],[.551,1.039,-1.158],[.628,.998,-1.161],[.646,.824,-1.13]])
 for(const sign of [-1,1]){
    block(metal,.636*sign,.888,-1.131,.126,.043,.115,.021)
    curve(rubber,.035,[[.549*sign,1.039,-1.158],[.405*sign,1.024,-1.15],[.29*sign,1.013,-1.149]])
    for(const d of [.289,.546])block(trim,d*sign,d>.4?1.039:1.013,-1.154,.022,.074,.073,.01)
 }
 for(let j=-2;j<=2;j++)block(j===0?trim:lip,j*.051,.926,-.94,.03,.017,.088,.007,0,-.18)
 const mesh=mergeGeometries(pieces)
 for(const g of pieces)g.dispose()
 const finish=new T.MeshStandardMaterial({vertexColors:true,roughness:.36,metalness:.16})
 return Array.from({length:carCount},(_,i)=>{
    const car=new T.Mesh(mesh,finish)
    car.name='车厢 '+(i+1)
    car.castShadow=car.receiveShadow=true
    parent.add(car)
    return car
 })
}
