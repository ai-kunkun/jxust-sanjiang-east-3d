import * as T from 'three'

// Eight metre bands of actual tapered grass blades at the edge of the camera.
// Static integer roots keep the texture fixed on the ground when the eye moves.
export function lawn(scene,U,small) {
 const tiles=small?19:31,cell=1.5,div=small?16:20
 const count=tiles*tiles*div*div
 const g=new T.InstancedBufferGeometry()
 g.setAttribute('position',new T.Float32BufferAttribute([-.5,0,0,.5,0,0,.2,1,0],3))
 const seeds=new Float32Array(count*4)
 let index=0
 for(let j=0;j<tiles;j++)for(let i=0;i<tiles;i++){
    for(let z=0;z<div;z++)for(let x=0;x<div;x++){
       seeds[index++]=i-Math.floor(tiles/2);seeds[index++]=j-Math.floor(tiles/2)
       seeds[index++]=x/div;seeds[index++]=z/div
    }
 }
 g.setAttribute('grass',new T.InstancedBufferAttribute(seeds,4))
 g.instanceCount=count
 const center=new T.Vector2()
 const m=new T.ShaderMaterial({
    side:T.DoubleSide,
    uniforms:{...U,gridCenter:{value:center},span:{value:tiles*cell*.49},cell:{value:cell},baseY:{value:.008}},
    vertexShader:`
      #include <common>
      #include <logdepthbuf_pars_vertex>
      attribute vec4 grass;
      uniform vec2 gridCenter;
      uniform float cell,span,baseY,uTime,uSnow;
      uniform sampler2D uNoise;
      varying float tint,light,tip;
      vec3 hash32(vec2 p){
        vec3 a=fract(vec3(p.xyx)*vec3(.10439,.1261,.1031));
        a+=dot(a,a.yzx+33.33);
        return fract((a.xxy+a.yzz)*a.zyx);
      }
      void main(){
        vec2 root=(grass.xy+gridCenter+grass.zw)*cell;
        vec3 noise=hash32(root);
        root+=.096*(noise.xy-.5);
        float distance=length(root-cameraPosition.xz);
        float detail=(1.-smoothstep(span*.51,span,distance))*(1.-uSnow);
        if(root.x<143.4||root.x>252.65||root.y<23.5||root.y>151.3||detail<.015){gl_Position=vec4(2.,2.,2.,1.);return;}
        vec3 ground=texture2D(uNoise,root*.098).rgb;
        tip=position.y;
        tint=noise.z;
        float theta=noise.x*6.283;
        float h=(.044+.082*noise.y*noise.y)*(.45+ground.r);
        float w=(.013+.014*noise.y)*(.89+.97*smoothstep(1.,9.,distance));
        vec2 lean=vec2(cos(theta),sin(theta));
        float wind=sin(uTime*1.21+dot(root,vec2(.37,1.1)));
        vec2 p=root+lean*w*position.x+tip*h*(lean.yx*vec2(.482,-.5)+vec2(.136*wind,.069));
        gl_Position=projectionMatrix*viewMatrix*vec4(p.x,baseY-.002+h*tip*detail,p.y,1.);
        light=(.56+ground.b*.78)*(.31+.56*noise.x+tip*.83);
        #include <logdepthbuf_vertex>
      }`,
    fragmentShader:`
      #include <common>
      #include <logdepthbuf_pars_fragment>
      uniform float uDusk,uNight,uRain,uAutumn,uSpring;
      varying float tint,light,tip;
      void main(){
        #include <logdepthbuf_fragment>
        vec3 c=mix(vec3(.092,.161,.018),vec3(.415,.44,.081),tint*tint);
        c=mix(c,vec3(.365,.219,.043),uAutumn*.73);
        c*=light*mix(vec3(1.),vec3(.479,.344,.328),uDusk)*(1.-.91*uNight)*(1.-uRain*.43);
        gl_FragColor=vec4(c,1.);
        #include <colorspace_fragment>
      }`
 })
 const blades=new T.Mesh(g,m)
 blades.name='East lawn · wind-blown grass'
 blades.frustumCulled=false;blades.visible=false;scene.add(blades)
 return (camera,tier,studio=false)=>{
   const {x,y,z}=camera.position
   blades.visible=tier>0&&y<8&&x>131&&x<267&&z>12&&z<163&&!studio
   if(blades.visible)center.set(Math.floor(x/cell),Math.floor(z/cell))
 }
}
