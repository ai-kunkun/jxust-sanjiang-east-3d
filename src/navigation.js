// Horizontal collision and walkable heights share the metric Blender grid.
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x))
const dist2=(x,z,a,b)=>(x-a)**2+(z-b)**2
export function inside(ring,x,z) {
  let yes=false
  for (let i=0,j=ring.length-1;i<ring.length;j=i++){
    const [x1,z1]=ring[j], [x2,z2]=ring[i]
    if ((z1>z)!==(z2>z) && x<(x2-x1)*(z-z1)/(z2-z1)+x1) yes=!yes
  }
  return yes
}
function nearEdge(ring,x,z,r){
  for(let i=0,j=ring.length-1;i<ring.length;j=i++){
    const [ax,az]=ring[j], [bx,bz]=ring[i]
    const dx=bx-ax,dz=bz-az
    const t=clamp(((x-ax)*dx+(z-az)*dz)/(dx*dx+dz*dz||1),0,1)
    if(dist2(x,z,ax+t*dx,az+t*dz)<r*r)return true
  }
  return false
}
const rel=(x,z,o)=>[(x-o.x)*o.c+(z-o.z)*o.s,(z-o.z)*o.c-(x-o.x)*o.s]
const orient=(x,z,angle)=>({x,z,c:Math.cos(angle),s:Math.sin(angle)})
export function bounds(points) {
  let l=Infinity,t=Infinity,r=-Infinity,b=-Infinity
  for(const [x,z] of points){l=Math.min(l,x);t=Math.min(t,z);r=Math.max(r,x);b=Math.max(b,z)}
  return [l,t,r,b]
}
class Grid {
  cells=new Map()
  insert(item,box) {
    let [a,b,c,d]=box
    for (let i=Math.floor((a-6)/24);i<=Math.floor((c+6)/24);i++)
      for(let j=Math.floor((b-6)/24);j<=Math.floor((d+6)/24);j++){
        const id=i*2048+j
        if(!this.cells.has(id))this.cells.set(id,[])
        this.cells.get(id).push(item)
      }
  }
  at(x,z){return this.cells.get(Math.floor(x/24)*2048+Math.floor(z/24))||[]}
}

export function worldPhysics(site) {
  const grid=new Grid(),cover=new Grid()
  const bridges=site.bridges.map(([name,x,z,a,length,width,rise])=>({...orient(x,z,a),length,width,rise,name}))
  const steps=site.steps.map(([x,z,a,w,d,top,base])=>({...orient(x,z,a),w,d,top,base}))
  for(const b of site.buildings){
    const box=bounds(b.rings[0])
    if(!b.manual)grid.insert({polygon:b.rings,height:b.height,base:0},box)
    cover.insert({box,height:b.height},box)
    if(b.type==='gallery')grid.insert({polygon:b.rings,height:b.height,base:6.9},box)
  }
  function addBox(x,z,w,d,height,t=0,base=0,type='solid'){
    const a=Math.abs(Math.cos(t)),b=Math.abs(Math.sin(t)),u=(w*a+d*b)/2,v=(d*a+w*b)/2
    const box=[x-u,z-v,x+u,z+v]
    grid.insert({...orient(x,z,t),w,d,height,base,type},box)
    if(height>2.7)cover.insert({box,height},box)
  }
  for(const r of site.obstacles)addBox(...r)
  for(const [x,z] of site.basins||[])addBox(x,z,6.2,6.2,10.65)
  for(const [x,z,h,k] of site.trees) {
    addBox(x,z,.34,.34,h*.65,0,0,'tree')
    const r=h*(k===3?.25:.46)
    const box=[x-r,z-r,x+r,z+r]
    cover.insert({box,height:h*1.09},box)
  }
  for(const [x,z] of site.lights)addBox(x,z,.32,.32,7.4)
  for(const [x,z,w,d,h,lo] of [[0,0,107,105,36,21.7],[233.65,359,102,60,33,10.7],
     [68,-612,62,10,8.1,6.3],[0,351,.39,.39,18,0]])addBox(x,z,w,d,h,0,lo)
  if(site.libraryBank)for(const w of [1,-1]){
    for(const x of [0,1])addBox(x*44.8*w,(1-x)*44.8*w,x?6:95,x?95:6,19.28,0,17.06)
  }
  for (const s of [-1,1])addBox(s*1.98,351,.28,.28,16)
  // The floor already follows stair surfaces. A second platform box around them
  // would block walkers on the final riser, so only flight needs those solids.
  for (const q of steps)if(q.base===q.top) {
    addBox(q.x+q.s*q.d/2,q.z-q.c*q.d/2,q.w,q.d,q.top,Math.atan2(q.s,q.c),0,'podium')
  }
  function maxHeight(x,z,margin=2.9){
    let h=0
    for(const ob of cover.at(x,z)) {
      const [l,t,r,b]=ob.box
      if(x>=l-margin && x<=r+margin && z>=t-margin && z<=b+margin)h=Math.max(h,ob.height)
    }
    return h
  }
  function blocked(x,z,feet,head,rad=.37,walking=false) {
    for(const item of grid.at(x,z)) {
      if(head<=item.base || feet>=item.height-.012 || (walking && item.type==='podium'))continue
      if(item.polygon){
        const [outer,...holes]=item.polygon
        if ((inside(outer,x,z)||nearEdge(outer,x,z,rad))&&!holes.some(p=>inside(p,x,z)&&!nearEdge(p,x,z,rad)))return true
      } else {
        const [u,v]=rel(x,z,item)
        if(Math.abs(u)<=item.w/2+rad&&Math.abs(v)<=item.d/2+rad)return true
      }
    }
    return false
  }
  function water(x,z,rad=0) {
    return site.water.some(([p,...holes])=>(inside(p,x,z)||(rad>0&&nearEdge(p,x,z,rad)))&&!holes.some(h=>inside(h,x,z)))
  }
  function bank(x,z){
    const b=site.libraryBank
    if(!b)return null
    const [m0,m1,r0,r1,top,base]=b
    const q=Math.max(Math.abs(x),Math.abs(z))
    if(q>m1)return null
    const r=Math.hypot(x,z)
    if(r>r1)return null
    return top+(base-top)*Math.max(0,(q-m0)/(m1-m0),(r-r0)/(r1-r0))
  }
  function floor(x,z) {
    for(const q of bridges) {
      const [u,v]=rel(x,z,q)
      if(Math.abs(u)>q.length/2+.09||Math.abs(v)>q.width/2+.22)continue
      if(Math.abs(v)>q.width/2-.56)return null
      return .108+q.rise*Math.pow(Math.max(0,Math.cos(Math.PI*u/q.length)),1.48)
    }
    for(const q of steps){
      const [u,v]=rel(x,z,q)
      if(Math.abs(u)<=q.w/2&&v<=.04&&v>=-q.d-.04)return q.base+(q.top-q.base)*clamp(-v/q.d,0,1)
    }
    const slope=bank(x,z)
    if(slope!==null)return slope
    if(water(x,z,.39))return null
    for(const [cx,cz,r] of site.basins||[])if(dist2(x,z,cx,cz)<(r+.31)**2)return null
    return .135
  }
  function height(x,z){
    if(Math.abs(x)>1050||Math.abs(z)>950)return null
    if(!inside(site.boundary,x,z)&&!(z>=391&&z<=471&&x>-455&&x<=525)&&!(x>500&&x<563&&z<418&&z>=-400))return null
    let h=floor(x,z)
    if(h===null||blocked(x,z,h+.012,h+1.78,.37,true))return null
    return h
  }
  function safe(x,z){
    let h=height(x,z)
    if(h!==null)return [x,h+1.65,z]
    for(let r=.66;r<=185;r+=r<16?.6:r<60?1.7:4){
      const n=Math.min(100,Math.ceil(12+r*3))
      for(let i=0;i<n;i++){
        const a=i*2*Math.PI/n,X=x+Math.cos(a)*r,Z=z+Math.sin(a)*r
        h=height(X,Z)
        if(h!==null)return [X,h+1.65,Z]
      }
    }
    return [1.35,1.785,438.92]
  }
  function free(x,y,z) {
    const g=floor(x,z)
    if(y<(g===null?(water(x,z)?-.2:1.26):g+.72)||y>760||Math.abs(x)>1140||Math.abs(z)>1000)return false
    return !blocked(x,z,y-.49,y+.32,.32)
  }
  // Split displacement to limit tunnelling. Try the complete vector first, then slide.
  function move(p,dx,dy,dz,fly=false){
    let h=fly?null:floor(p.x,p.z)
    const n=Math.ceil(Math.hypot(dx,dy,dz)/.18)||1
    dx/=n;dy/=n;dz/=n
    function tryStep(u,v,w) {
      const X=p.x+u,Y=p.y+v,Z=p.z+w
      if(fly){
        if(!free(X,Y,Z))return false
        p.y=Y
      }else{
        const g=height(X,Z)
        if(g===null||h===null||Math.abs(g-h)>.26)return false
        h=g
      }
      p.x=X;p.z=Z
      return true
    }
    for(let i=0;i<n;i++){
      if(!tryStep(dx,dy,dz)){
        if(dx)tryStep(dx,0,0)
        if(fly&&dy)tryStep(0,dy,0)
        if(dz)tryStep(0,0,dz)
      }
    }
    return fly?p.y:(h??.135)+1.65
  }
  return {height,floor,safe,free,move,blocked,maxHeight,water,bridges}
}
