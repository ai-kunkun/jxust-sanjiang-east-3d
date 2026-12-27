// Local, deterministic volume bake for the panoramic cumulus layer.
// Build via sky_bake.py. No photo, cubemap, network or renderer required.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <random>
#include <thread>
#include <vector>
#include <atomic>
namespace {
constexpr int W=4096,H=896,Z=544,S=8;
constexpr int NX=W/S,NY=H/S,NZ=Z/S;
constexpr float PI=3.14159265f;
static float grid[NZ][NY][NX];
static float field[128][128][128];
static unsigned char pixels[H][W][3];
std::mt19937 rng(195812);
float rand1(){return float(rng())/4294967296.f;}
float sat(float a){return std::min(1.f,std::max(0.f,a));}
float mix(float a,float b,float k){return a+(b-a)*k;}
float curve(float t){return t*t*(3-2*t);}
template <int D,int Y,int X>
inline float sample(const float (&data)[D][Y][X],float x,float y,float z,bool noise) {
   int u=int(floorf(x)),v=int(floorf(y)),w=int(floorf(z));
   float a=x-u,b=y-v,c=z-w;
   if(noise){a=curve(a);b=curve(b);c=curve(c);}
   else if(v<0||w<0||v>=Y-1||w>=D-1)return -80;
   int i=u&(X-1),j=(u+1)&(X-1);
   int l=noise?v&127:v,r=noise?(v+1)&127:v+1;
   int p=noise?w&127:w,q=noise?(w+1)&127:w+1;
   return mix(mix(mix(data[p][l][i],data[p][l][j],a),mix(data[p][r][i],data[p][r][j],a),b),
              mix(mix(data[q][l][i],data[q][l][j],a),mix(data[q][r][i],data[q][r][j],a),b),c);
}
float n(float x,float y,float z){return sample(field,x,y,z,true);}
void puff(float x,float y,float z,float rx,float ry,float rz){
   float norm=std::min({rx,ry,rz});
   float rad=1+73/norm;
   for(int w=std::max(0,int((z-rad*rz)/S));w<NZ&&w*S<z+rad*rz;w++){
     float dz=(w*S-z)/rz;
     for(int v=std::max(0,int((y-rad*ry)/S));v<NY&&v*S<y+rad*ry;v++){
        float dy=(v*S-y)/ry,rem=rad*rad-dy*dy-dz*dz;
        if(rem<0)continue;
        float dx=sqrtf(rem)*rx;
        for(int u=int(floorf((x-dx)/S));u*S<x+dx;u++){
           float xx=(u*S-x)/rx;
           float &f=grid[w][v][u&(NX-1)];
           float k=norm*(1-sqrtf(dz*dz+dy*dy+xx*xx));
           float b=sat(1.f-fabsf(k-f)*.064f);
           f=std::max(f,k)+3.90625f*b*b;
        }
     }
   }
}
void tower(float x,float y,float z,float r,float height){
   puff(x,y,z,1.67f*r,r*.66f,r);
   for(int i=0;i<6;i++){
      float v=i*.16f;
      float tx=x+(rand1()-.55f)*r*.86f,ty=y+height*v,tz=z+(rand1()-.47f)*r*.63f;
      float size=r*(1.03f-v*.49f)*(.83f+rand1()*.25f);
      puff(tx,ty,tz,size,size*.83f,size);
      for(int j=0;j<17;j++){
          float a=rand1()*2*PI,b=rand1()*1.87f-.71f;
          float u=tx+size*cosf(a)*cosf(b)*.94f;
          float q=tz+size*sinf(a)*cosf(b)*.91f;
          float p=ty+size*sinf(b)*.86f;
          float rr=size*(.19f+.25f*rand1());
          puff(u,p,q,rr,rr*.93f,rr);
      }
   }
}
float rho(float x,float y,float z,bool detail){
   if(y<10||y>H-13||z<5||z>Z-10)return 0;
   float base=sample(grid,x/S,y/S,z/S,false);
   if(base< -59)return 0;
   const float k=1.f/64;
   float l=n(x*k*2,y*k*2,z*k*2);
   float a=x*k+l*.23f,b=y*k+l*.08f,c=z*k-l*.16f;
   float turbulence=n(a,b,c)*31.f+l*16.f+n(4*a,4*b,4*c)*9.3f+n(8*a,8*b,8*c)*5.05f;
   if(detail)turbulence+=2.7f*n(16*a,16*b,16*c)+1.84f*n(32*a,32*b,32*c)+.99f*n(64*a,64*b,64*c);
   return sat((base+turbulence-8)*.067f)*curve(sat((y-13)*.034f));
}
void ray(int u,int v){
   const float x=u+.5f,y=v+.5f;
   float light=0,alpha=0;
   uint32_t a=(u*382349u+v*1450987u)^654354351u;
   a=(a^(a>>16))*0x85ebca6bu;
   float jitter=float(a&0xffff)/65536.f;
   for(float z=14+jitter*2.9f;z<Z-12&&alpha<.999f;){
     float distance=sample(grid,x/S,y/S,z/S,false);
     if(distance< -39){z+=std::max(4.f,(-distance-33)*.66f);continue;}
     float density=rho(x,y,z,true);
     float stride=(density<.002f&&distance< -17)?5.4f:2.71f;
     if(density>.0001f){
        float sunlight=.0f;
        for(float q:{4.f,12.f,22.f,37.f,60.f,92.f,137.f}){
           sunlight+=rho(x-q*.53f,y+q*.711f,z-q*.464f,false)*(.118f+.0015f*q);
        }
        float direct=expf(-2.3f*sunlight);
        float ambient=.077f+.39f*sat(y*.00228f)+.058f*(1-density);
        float phase=.89f+.12f*sat((y-70)*.005f);
        float scatter=ambient+phase*direct;
        float weight=(1-alpha)*(1-expf(-.112f*density*stride));
        light+=scatter*weight;alpha+=weight;
     }
     z+=stride;
   }
   // Straight alpha and premultiplied illumination survive lossy compression.
   pixels[H-v-1][u][0]=uint8_t(255*sat(alpha)+.5f);
   pixels[H-v-1][u][1]=uint8_t(255*sat(light*.74f)+.5f);
   pixels[H-v-1][u][2]=pixels[H-v-1][u][1];
}
}
int main(){
   for(auto &s:field)for(auto &r:s)for(auto &v:r)v=rand1()*2-1;
   for(auto &s:grid)for(auto &r:s)for(auto &v:r)v=-84;
   // Low banks on the horizon, cumulus congestus higher up and a clear zenith.
   for(int i=0;i<39;i++)puff(i*104+rand1()*65,64+rand1()*57,385+rand1()*32,122+rand1()*135,42+rand1()*59,65);
   tower(205,149,237,99,159);
   tower(568,164,213,161,234);
   tower(847,115,389,79,117);
   tower(1394,129,242,123,145);
   tower(1610,146,263,89,83);
   tower(1842,155,263,81,114);
   tower(1960,167,284,104,179);
   tower(2107,119,155,76,87);
   tower(2337,122,321,113,111);
   tower(2480,174,366,105,124);
   tower(2925,126,254,113,259);
   tower(3201,181,193,147,267);
   tower(3381,181,310,97,196);
   tower(3869,136,247,94,98);
   std::atomic<int> row{0};
   std::vector<std::thread> threads;
   for(int i=0;i<5;i++)threads.emplace_back([&row](){
      for(;;){int v=row++;if(v>=H)break;for(int u=0;u<W;u++)ray(u,v);}
   });
   for(auto &t:threads)t.join();
   return fwrite(pixels,1,sizeof(pixels),stdout)==sizeof(pixels)?0:1;
}
