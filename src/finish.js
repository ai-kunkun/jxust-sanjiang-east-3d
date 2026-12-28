// One optional full-resolution pass. Reconstruct view positions from the
// perspective depth attachment. Contact shading enhances small eaves, window recesses,
// branches and kerbs without baking a particular hour into the mesh.
import * as T from 'three'

export function finish(renderer,weather){
 const screen=new T.Scene(),eye=new T.OrthographicCamera(-1,1,1,-1,0,1)
 const size=new T.Vector2(),perspective=new T.Vector2()
 const material=new T.ShaderMaterial({
    depthTest:false,depthWrite:false,
    uniforms:{...weather.U,tScene:{value:null},tDepth:{value:null},uPixels:{value:size},uScale:{value:perspective},uNear:{value:1},uFar:{value:1}},
    vertexShader:`
      varying vec2 vTex;
      void main(){vTex=uv;gl_Position=vec4(position.xy,0.,1.);}
    `,
    fragmentShader:`
     varying vec2 vTex;
     uniform sampler2D tScene,tDepth;
     uniform vec2 uPixels,uScale;
     uniform float uNear,uFar,uVesper,uDusk,uNight,uSnow;
     vec3 pos(vec2 uv){
        float z=texture2D(tDepth,uv).x;
        float d=uNear*uFar/mix(uFar,uNear,z);
        return vec3((uv*2.-1.)*uScale,-1.)*d;
     }
     float hash(vec2 xy){
        return fract(52.982*fract(dot(xy,vec2(.06711056,.00583715))));
     }
     float ssao(vec3 p){
        float d=-p.z;
        if(d>395.||d<.16)return 0.;
        vec2 delta=1./uPixels;
        vec3 dx1=pos(vTex+vec2(delta.x,0.))-p;
        vec3 dx2=p-pos(vTex-vec2(delta.x,0.));
        vec3 dy1=pos(vTex+vec2(0.,delta.y))-p;
        vec3 dy2=p-pos(vTex-vec2(0.,delta.y));
        vec3 n=normalize(cross(abs(dx1.z)<abs(dx2.z)?dx1:dx2,abs(dy1.z)<abs(dy2.z)?dy1:dy2));
        float rad=clamp(d*.046+.81,.94,8.);
        float px=min(rad*uPixels.y/(d*2.*uScale.y),76.);
        float rand=hash(gl_FragCoord.xy);
        float angle=rand*6.2831853;
        vec2 dir=vec2(cos(angle),sin(angle));
        float occlusion=0.;
        float weight=.0;
        for(int j=0;j<16;j++){
           float t=(float(j)+.41+rand*.57)*.0625;
           float radius=1.3+(t*t*.78+t*.22)*px;
           vec2 coord=vTex+delta*floor(dir*radius+.5);
           dir=mat2(-.73737,.67549,-.67549,-.73737)*dir;
           vec3 v=pos(coord)-p;
           float r2=dot(v,v);
           float horizon=dot(n,v)-(.0013+.00017*d);
           float occ=max(0.,horizon*inversesqrt(.0001+r2)-.071);
           float w=1.-smoothstep(.45,1.,t)*.4;
           occlusion+=occ*w*max(0.,1.-r2/(rad*rad));
           weight+=w;
        }
        return min(.48,occlusion*1.98/weight)*(1.-smoothstep(235.,395.,d));
     }
     void main(){
        vec3 rgb=texture2D(tScene,vTex).rgb;
        vec3 p=pos(vTex);
        float occlusion=ssao(p);
        rgb*=vec3(1.)-occlusion*vec3(1.03,1.,.95);
        float dark=max(uNight,max(uVesper,uDusk*.68));
        if(dark>.08){
           vec3 aura=vec3(.0);
           for(int i=0;i<8;i++){
             float j=float(i)*2.39996;
             vec2 s=vec2(cos(j),sin(j))*exp2(float(i)*.405+.74)/uPixels;
             vec3 h=texture2D(tScene,vTex+s).rgb;
             aura+=max(vec3(.0),h-.67);
           }
           rgb+=aura*(.065*dark);
        }
        float y=dot(rgb,vec3(.2126,.7152,.0722));
        rgb=(rgb*.971+vec3(y)*.029)*mix(.955,1.056,smoothstep(.055,.63,y));
        vec2 corner=(vTex-.5)*1.45;
        rgb*=1.-dot(corner,corner)*.072;
        gl_FragColor=vec4(rgb,1.);
        #include <colorspace_fragment>
     }
    `
 })
 screen.add(new T.Mesh(new T.PlaneGeometry(2,2),material))
 let target
 function render(scene,camera){
    renderer.getDrawingBufferSize(size)
    if(!target||target.width!==size.x||target.height!==size.y){
       target?.dispose()
       const depth=new T.DepthTexture(size.x,size.y,T.UnsignedIntType)
       target=new T.WebGLRenderTarget(size.x,size.y,{
          depthTexture:depth,samples:Math.min(4,renderer.capabilities.maxSamples),
          colorSpace:T.SRGBColorSpace,minFilter:T.LinearFilter,magFilter:T.LinearFilter
       })
       material.uniforms.tScene.value=target.texture
       material.uniforms.tDepth.value=target.depthTexture
    }
    const m=camera.projectionMatrix.elements
    perspective.set(1/m[0],1/m[5]);material.uniforms.uNear.value=camera.near;material.uniforms.uFar.value=camera.far
    renderer.setRenderTarget(target)
    renderer.render(scene,camera)
    const {calls,triangles}=renderer.info.render
    renderer.setRenderTarget(null)
    renderer.render(screen,eye)
    return {calls:calls+1,triangles:triangles+2}
 }
 function release(){if(target){target.dispose();target=null;material.uniforms.tScene.value=null;material.uniforms.tDepth.value=null}}
 return {render,release}
}
