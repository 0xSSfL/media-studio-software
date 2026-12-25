/* Original Houma CPU z-buffer, Gouraud lighting and object-space printed weave.
   Input: pixel x,y, camera depth, linear shaded RGB, local/model x,y,z, mat id.
   No GPU, Blender binary or external art needed at runtime. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#define LO(a,b) ((a)<(b)?(a):(b))
#define HI(a,b) ((a)>(b)?(a):(b))
static float tri(float x){return fabsf(x-floorf(x+.5f))*2.;}
void paint3(unsigned char *rgba,float *depth,int W,int H,const float *v,const int *tris,int nt){
 for(int t=0;t<nt;t++){
  const float *a=v+10*tris[3*t],*b=v+10*tris[3*t+1],*c=v+10*tris[3*t+2];
  float abx=b[0]-a[0],aby=b[1]-a[1],acx=c[0]-a[0],acy=c[1]-a[1],cross=abx*acy-aby*acx;
  if(fabsf(cross)<.000002f)continue;
  int lx=HI(0,(int)floorf(LO(a[0],LO(b[0],c[0])))), rx=LO(W-1,(int)ceilf(HI(a[0],HI(b[0],c[0])))), ty=HI(0,(int)floorf(LO(a[1],LO(b[1],c[1])))), by=LO(H-1,(int)ceilf(HI(a[1],HI(b[1],c[1]))));
  float ib=1./cross;
  for(int y=ty;y<=by;y++)for(int x=lx;x<=rx;x++){
   float dx=x+.5f-a[0],dy=y+.5f-a[1],u=(dx*acy-dy*acx)*ib,w=(abx*dy-aby*dx)*ib,h=1.-u-w;
   if(u<-.00003f||w<-.00003f||h<-.00003f)continue;
   int k=y*W+x;float z=h*a[2]+u*b[2]+w*c[2];if(z<=depth[k])continue;depth[k]=z;
   float R=h*a[3]+u*b[3]+w*c[3],G=h*a[4]+u*b[4]+w*c[4],B=h*a[5]+u*b[5]+w*c[5];
   float X=h*a[6]+u*b[6]+w*c[6],Y=h*a[7]+u*b[7]+w*c[7],Z=h*a[8]+u*b[8]+w*c[8], q=1;
   int mat=(int)(a[9]+.01);
   if(mat==1){/* velvet warp and very subtle nap */
    q=1.+.010f*(tri(X*930.+.15*tri(Z*34.))-.5f)+.013f*(tri((Z+.72*Y)*870.)-.5f)+.018f*sinf(37.*(X+Y)+3.*sinf(26.*Z));
   }else if(mat==2){q=1.+.034f*sinf((Z+Y*.17)*2200.+sinf(X*19.)*.75)+.027f*sinf((Z+Y*.22)*771.+1.7*sinf(X*10.));}
   else if(mat==3){/* double medallions / woven stripe on hand-printed kilim: UV units 0..1 */
    float cellY=floorf(Z*2.7+.5), a=tri(X*4.1+.5*cellY),b=tri(Z*2.7);
    float dist=a*.98+b,edge=fabsf(dist-.80), inner=fabsf(dist-.48), ribbon=tri(Z*2.7+.5f);
    if(edge<.14){R*=.65;G*=.57;B*=.63;} if(edge<.045||inner<.075){R*=1.18;G*=1.80;B*=1.95;} if(dist<.11){R*=.74;G*=.95;B*=1.42;}
    if(ribbon<.07){R*=.72;G*=.72;B*=.9;} if(ribbon<.027){R*=1.55;G*=2.3;B*=2.15;}
    q=1.+.025*(tri(X*148.)-.5)+.025*(tri(Z*124.)-.5);
   }else if(mat==4){q=1.+.017f*sinf((X+Z)*1201.);}
   unsigned char *p=rgba+4*k;p[0]=(unsigned char)HI(0,LO(255.,R*q));p[1]=(unsigned char)HI(0,LO(255.,G*q));p[2]=(unsigned char)HI(0,LO(255.,B*q));p[3]=255;
  }
 }
}
