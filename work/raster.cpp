#include <cmath>
#include <algorithm>
extern "C" void raster(int W,int H,int nf,const double*V,const double*N,const int*F, int id, float*depth,int*ids,float*normal){
 for(int k=0;k<nf;k++){int a=F[3*k]*3,b=F[3*k+1]*3,c=F[3*k+2]*3;double ax=V[a],ay=V[a+1],bx=V[b],by=V[b+1],cx=V[c],cy=V[c+1];
 double den=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax);if(den>=-1e-8)continue;
 int x0=std::max(0,(int)std::floor(std::min({ax,bx,cx}))),x1=std::min(W-1,(int)std::ceil(std::max({ax,bx,cx})));
 int y0=std::max(0,(int)std::floor(std::min({ay,by,cy}))),y1=std::min(H-1,(int)std::ceil(std::max({ay,by,cy})));
 for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){double u=((x+.5-ax)*(cy-ay)-(y+.5-ay)*(cx-ax))/den,v=((bx-ax)*(y+.5-ay)-(by-ay)*(x+.5-ax))/den,w=1-u-v;if(u<0||v<0||w<0)continue;
 int p=y*W+x;double z=V[a+2]*w+V[b+2]*u+V[c+2]*v;if(z<=depth[p])continue;depth[p]=z;ids[p]=id;
 for(int j=0;j<3;j++)normal[3*p+j]=w*N[a+j]+u*N[b+j]+v*N[c+j];
 }}
}
