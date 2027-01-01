// Máy dựng màn game bằng CPU: đọc tệp cảnh .gpv do studio/canh.py ghi ra, in khung RGB thô ra stdout.
//   dung <canh.gpv> <khung đầu> <số khung>
// Khử răng cưa 4 mẫu, bóng đổ mềm, che khuất môi trường, chất lỏng động, mặt nhân vật vẽ bằng công thức, quầng sáng.
// Không dùng Canvas, trình duyệt, GPU hay thư viện ngoài. Biên dịch: g++ -O3 -ffast-math -march=native -fopenmp -std=c++17
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
#include <omp.h>
using namespace std;
struct V{float x,y,z;V operator+(V b)const{return{x+b.x,y+b.y,z+b.z};}V operator-(V b)const{return{x-b.x,y-b.y,z-b.z};}
 V operator*(float k)const{return{x*k,y*k,z*k};}V operator*(V b)const{return{x*b.x,y*b.y,z*b.z};}V&operator+=(V b){x+=b.x;y+=b.y;z+=b.z;return*this;}};
static inline float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V cross(V a,V b){return{a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
static inline V chuan(V a){return a*(1/sqrtf(dot(a,a)+1e-12f));}
static inline float kep(float x,float a=0,float b=1){return x<a?a:x>b?b:x;}
static inline float em(float a,float b,float x){x=kep((x-a)/(b-a));return x*x*(3-2*x);}
static inline V tron(V a,V b,float k){return a+(b-a)*k;}
static inline float tronf(float a,float b,float k){return a+(b-a)*k;}

// ---------- tệp cảnh ----------
struct Khoi{float m[12],s[3],r,c[3],vl,ex[2],hinh;};           // ma trận cứng 3x4, nửa kích thước, bo góc, màu, vật liệu, tham số, hình
struct Hat{float p[3],s,c[3],a,k,g;};                            // hạt: vị trí, cỡ, màu, độ đậm, kiểu, góc
struct Mat{float v[28];};                                        // tham số một khuôn mặt
struct CamF{float mat[3],nham[3],fov,nghieng,bong[3],t,mucLong,loe,toi,khoi;};
struct Dau{char ma[4];int W,H,nf,nTinh,nAnh;float mt[64];};
struct Anh{int w,h;vector<uint8_t>d;};
static Dau D;static vector<Khoi>tinh;static vector<Anh>anhs;static vector<uint64_t>vt;static FILE*F;
enum{NHUA,SAN,LONG,SANG,SOC,MATVL,KIMLOAI,BANG,DAANH,TOC,VAI,DAT};

// ---------- lưới ----------
struct Dinh{V p,n,g;};                                          // p: trên hình đơn vị; g: dấu góc (chỉ hộp bo)
struct Luoi{vector<Dinh>d;vector<int>t;};
static Luoi hop[3],cau[2],tru[2],non,xuyen,phale,vayx;
static Luoi taoHop(int k){Luoi L;int n=4*(k+1),m=2*(k+1);
 for(int j=0;j<m;j++)for(int i=0;i<n;i++){int qi=i/(k+1),qj=j/(k+1);float a=(qi+(k?float(i%(k+1))/k:.5f))*float(M_PI/2),b=-float(M_PI/2)+(qj+(k?float(j%(k+1))/k:.5f))*float(M_PI/2);
  if(!k)b=qj?.6155f:-.6155f;V u{cosf(b)*cosf(a),sinf(b),cosf(b)*sinf(a)};static const float sx[]={1,-1,-1,1},sz[]={1,1,-1,-1};L.d.push_back({u,u,{sx[qi],qj?1.f:-1.f,sz[qi]}});}
 for(int j=0;j+1<m;j++)for(int i=0;i<n;i++){int a=j*n+i,b=j*n+(i+1)%n,c=a+n,d=b+n;for(int q:{a,c,b,b,c,d})L.t.push_back(q);}
 for(int i=1;i+1<n;i++){for(int q:{0,i,i+1})L.t.push_back(q);int o=(m-1)*n;for(int q:{o,o+i+1,o+i})L.t.push_back(q);}return L;}
static Luoi taoHopSac(){Luoi L;for(int a=0;a<3;a++)for(int s=-1;s<2;s+=2){V n{a==0?float(s):0,a==1?float(s):0,a==2?float(s):0};int o=L.d.size();
  for(int i=0;i<4;i++){float u=(i&1)?1:-1,v=(i&2)?1:-1;V p=a==0?V{float(s),u,v}:a==1?V{v,float(s),u}:V{u,v,float(s)};L.d.push_back({{0,0,0},n,p});}
  if(s>0)for(int q:{o,o+1,o+2,o+1,o+3,o+2})L.t.push_back(q);else for(int q:{o,o+2,o+1,o+1,o+2,o+3})L.t.push_back(q);}return L;}
static Luoi xoay(const vector<pair<V,V>>&pr,int n){Luoi L;int m=pr.size();   // mặt cắt (bán kính, cao) + pháp tuyến
 for(int j=0;j<m;j++)for(int i=0;i<=n;i++){float a=i*2*float(M_PI)/n,c=cosf(a),s=sinf(a);V p=pr[j].first,q=pr[j].second;L.d.push_back({{p.x*c,p.y,p.x*s},{q.x*c,q.y,q.x*s},{0,0,0}});}
 for(int j=0;j+1<m;j++)for(int i=0;i<n;i++){int a=j*(n+1)+i,b=a+1,c=a+n+1,d=c+1;for(int q:{a,c,b,b,c,d})L.t.push_back(q);}return L;}
static void taoLuoi(){hop[0]=taoHopSac();hop[1]=taoHop(1);hop[2]=taoHop(3);
 for(int q=0;q<2;q++){int n=q?28:12,m=q?16:7;vector<pair<V,V>>p;for(int j=0;j<=m;j++){float a=-float(M_PI/2)+j*float(M_PI)/m;V u{cosf(a),sinf(a),0};p.push_back({u,u});}cau[q]=xoay(p,n);
  const float e=.06f;tru[q]=xoay({{{0,-1,0},{0,-1,0}},{{1-e,-1,0},{0,-1,0}},{{1,-1+e,0},{1,0,0}},{{1,1-e,0},{1,0,0}},{{1-e,1,0},{0,1,0}},{{0,1,0},{0,1,0}}},q?32:12);}
 non=xoay({{{0,-1,0},{0,-1,0}},{{1,-1,0},{0,-1,0}},{{1,-1,0},{.89f,.45f,0}},{{.02f,1,0},{.89f,.45f,0}}},20);
 {vector<pair<V,V>>p;for(int j=0;j<=10;j++){float a=j*2*float(M_PI)/10;p.push_back({{.82f+.18f*cosf(a),.18f*sinf(a),0},{cosf(a),sinf(a),0}});}xuyen=xoay(p,28);}
 {phale=Luoi();V q[6]={{1,0,0},{0,0,1},{-1,0,0},{0,0,-1},{0,1,0},{0,-1,0}};for(int i=0;i<4;i++)for(int h=4;h<6;h++){V a=q[i],b=q[(i+1)%4],c=q[h];V n=chuan(a+b+c);int o=phale.d.size();phale.d.push_back({a,n,{0,0,0}});phale.d.push_back({b,n,{0,0,0}});phale.d.push_back({c,n,{0,0,0}});for(int k:h==4?vector<int>{o,o+2,o+1}:vector<int>{o,o+1,o+2})phale.t.push_back(k);}}
 {int n=48;vayx=Luoi();for(int j=0;j<7;j++)for(int i=0;i<=n;i++){float k=j/6.f,a=i*2*float(M_PI)/n,r=.50f+.50f*powf(k,.72f)+.035f*k*k*sinf(a*12),y=1-2*k-.05f*k*k*sinf(a*12);V nn=chuan({cosf(a)*(1+.5f*k*cosf(a*12)),.55f,sinf(a)*(1+.5f*k*cosf(a*12))});vayx.d.push_back({{r*cosf(a),y,r*sinf(a)},nn,{0,0,0}});}
  for(int j=0;j<6;j++)for(int i=0;i<n;i++){int a=j*(n+1)+i,b=a+1,c=a+n+1,d=c+1;for(int q:{a,b,c,b,d,c})vayx.t.push_back(q);for(int q:{a,c,b,b,c,d})vayx.t.push_back(q);}}}

// ---------- nhiễu lặp mép, có mức thu nhỏ ----------
static vector<float>nhieu[2][6];
static float bam(int x,int y,int s){uint32_t h=x*374761393u+y*668265263u+s*2147483647u;h=(h^(h>>13))*1274126177u;return((h^(h>>16))&0xffffff)/16777216.f;}
static void taoNhieu(){for(int q=0;q<2;q++){auto&a=nhieu[q][0];a.assign(512*512,0);int tan[]={q?4:6,q?9:13,q?19:27,q?41:53};float bi[]={.52f,.27f,.14f,.07f};
  for(int y=0;y<512;y++)for(int x=0;x<512;x++){float v=0;for(int o=0;o<4;o++){int n=tan[o];float X=x*n/512.f,Y=y*n/512.f;int i=X,j=Y;float u=X-i,w=Y-j;u=u*u*(3-2*u);w=w*w*(3-2*w);auto g=[&](int a,int b){return bam(a%n,b%n,o+q*9);};v+=bi[o]*((g(i,j)*(1-u)+g(i+1,j)*u)*(1-w)+(g(i,j+1)*(1-u)+g(i+1,j+1)*u)*w);}a[y*512+x]=v;}
  for(int l=1;l<6;l++){int n=512>>l;auto&b=nhieu[q][l],&p=nhieu[q][l-1];b.resize(n*n);for(int y=0;y<n;y++)for(int x=0;x<n;x++)b[y*n+x]=.25f*(p[2*y*2*n+2*x]+p[2*y*2*n+2*x+1]+p[(2*y+1)*2*n+2*x]+p[(2*y+1)*2*n+2*x+1]);}}}
static float nh(int q,float u,float v,float muc){int l=(int)kep(muc,0,5),n=512>>l;u=(u-floorf(u))*n;v=(v-floorf(v))*n;int i=u,j=v;float a=u-i,b=v-j;i&=n-1;j&=n-1;int i2=(i+1)&(n-1),j2=(j+1)&(n-1);auto&t=nhieu[q][l];
 return(t[j*n+i]*(1-a)+t[j*n+i2]*a)*(1-b)+(t[j2*n+i]*(1-a)+t[j2*n+i2]*a)*b;}

// ---------- bộ nhớ khung ----------
struct Dc{float x,y,iw;V p,n,o;};                               // đỉnh đã chiếu
struct Tg{int a,b,c;int k;};
struct Cc{float e[9],iA;};
static int W,H;static vector<float>sau;static vector<uint32_t>ten;static vector<Dc>dc;static vector<Tg>tg;static vector<Cc>cc;
static const int SM=1536;static vector<float>sm;static V sX,sY,sZ,sC;static const float SR=15.f;
static vector<Khoi>kh;static vector<Hat>hat;static vector<Mat>mats;static CamF C;static V cx,cy,cz,ce;static float tieu;
static const float MX[4]={.375f,.875f,.125f,.625f},MY[4]={.125f,.375f,.625f,.875f};
static V mt(int i){return{D.mt[i],D.mt[i+1],D.mt[i+2]};}
// mt: 0 trời trên, 3 trời giữa, 6 trời dưới, 9 sương, 12 nắng, 15 hướng nắng, 18 môi trường, 21/24/27 chất lỏng tối-giữa-sáng,
//     38 > 0: in RGBA, nền trong suốt theo độ phủ của 4 mẫu
//     30 sương gần, 31 sương xa, 32 phát sáng chất lỏng, 33 mây, 34 sao, 35 cầu vồng, 36 kiểu chất lỏng, 37 quầng sáng

static inline V dua(const Khoi&k,V q){const float*m=k.m;return{m[0]*q.x+m[1]*q.y+m[2]*q.z,m[4]*q.x+m[5]*q.y+m[6]*q.z,m[8]*q.x+m[9]*q.y+m[10]*q.z};}
static const Luoi&chon(const Khoi&k,float px){int h=(int)k.hinh;switch(h){case 0:return hop[k.r<.004f||px<9?0:px<46?1:2];case 1:return cau[px>34];case 2:return tru[px>40];case 3:return non;case 4:return xuyen;case 5:return phale;case 7:return vayx;default:return hop[0];}}
static void dinh(const Khoi&k,const Dinh&d,V&p,V&n,V&o){V s{k.s[0],k.s[1],k.s[2]};V q;if((int)k.hinh==0){float r=min(k.r,min(s.x,min(s.y,s.z))*.999f);q={d.g.x*(s.x-r)+d.p.x*r,d.g.y*(s.y-r)+d.p.y*r,d.g.z*(s.z-r)+d.p.z*r};if(r<.004f||(d.p.x==0&&d.p.y==0&&d.p.z==0))q=d.g*s;n=dua(k,d.n);}
 else{q=d.p*s;n=chuan(dua(k,{d.n.x/max(s.x,1e-4f),d.n.y/max(s.y,1e-4f),d.n.z/max(s.z,1e-4f)}));}
 o={q.x/max(s.x,1e-5f),q.y/max(s.y,1e-5f),q.z/max(s.z,1e-5f)};p=dua(k,q)+V{k.m[3],k.m[7],k.m[11]};}
static void them(Dc a,Dc b,Dc c,int k,vector<Dc>&d,vector<Tg>&t){int o=d.size();d.push_back(a);d.push_back(b);d.push_back(c);t.push_back({o,o+1,o+2,k});}
static const float GAN=.12f;
static inline void chieu(Dc&v){V r=v.p-ce;float z=dot(r,cz);v.iw=1/z;v.x=W*.5f+dot(r,cx)*tieu*v.iw;v.y=H*.5f-dot(r,cy)*tieu*v.iw;}

static void chuanBi(){ // biến đổi đỉnh, cắt mặt gần, vẽ bản đồ bóng
 int nt=omp_get_max_threads();vector<vector<Dc>>vd(nt);vector<vector<Tg>>vtg(nt);vector<vector<array<V,3>>>vs(nt);
 #pragma omp parallel for schedule(dynamic,8)
 for(int i=0;i<(int)kh.size();i++){const Khoi&k=kh[i];int T=omp_get_thread_num();auto&d=vd[T];auto&t=vtg[T];V tam{k.m[3],k.m[7],k.m[11]};float R=sqrtf(k.s[0]*k.s[0]+k.s[1]*k.s[1]+k.s[2]*k.s[2]);
  V r=tam-ce;float z=dot(r,cz);bool thay=z>-R;float px=thay?tieu*R/max(z,.3f):0;if(thay&&z>R){float ex=(fabsf(dot(r,cx))-R)*tieu/z,ey=(fabsf(dot(r,cy))-R)*tieu/z;if(ex>W*.62f||ey>H*.62f||px<.35f)thay=false;}
  V q=tam-sC;bool bong=(int)k.vl!=LONG&&(int)k.vl!=SANG&&fabsf(dot(q,sX))<SR+R&&fabsf(dot(q,sY))<SR+R&&R>.02f;if(!thay&&!bong)continue;
  const Luoi&L=chon(k,thay?px:8);vector<Dc>tmp(L.d.size());for(size_t j=0;j<L.d.size();j++)dinh(k,L.d[j],tmp[j].p,tmp[j].n,tmp[j].o);
  if(bong)for(size_t j=0;j<L.t.size();j+=3)vs[T].push_back({tmp[L.t[j]].p,tmp[L.t[j+1]].p,tmp[L.t[j+2]].p});
  if(!thay)continue;int o=d.size();bool gan=z-R<GAN*1.5f;
  if(!gan){for(auto&v:tmp){chieu(v);d.push_back(v);}for(size_t j=0;j<L.t.size();j+=3){int a=o+L.t[j],b=o+L.t[j+1],c=o+L.t[j+2];float S=(d[b].x-d[a].x)*(d[c].y-d[a].y)-(d[b].y-d[a].y)*(d[c].x-d[a].x);if(S<0)t.push_back({a,c,b,i});}}
  else for(size_t j=0;j<L.t.size();j+=3){Dc v[3]={tmp[L.t[j]],tmp[L.t[j+1]],tmp[L.t[j+2]]},ra[4];int n=0;for(int e=0;e<3;e++){Dc&A=v[e],&B=v[(e+1)%3];float za=dot(A.p-ce,cz)-GAN,zb=dot(B.p-ce,cz)-GAN;if(za>=0)ra[n++]=A;if((za>=0)!=(zb>=0)){float u=za/(za-zb);Dc M;M.p=tron(A.p,B.p,u);M.n=tron(A.n,B.n,u);M.o=tron(A.o,B.o,u);ra[n++]=M;}}
   if(n<3)continue;for(int e=0;e<n;e++)chieu(ra[e]);for(int e=1;e+1<n;e++){float S=(ra[e].x-ra[0].x)*(ra[e+1].y-ra[0].y)-(ra[e].y-ra[0].y)*(ra[e+1].x-ra[0].x);if(S<0)them(ra[0],ra[e+1],ra[e],i,d,t);}}}
 dc.clear();tg.clear();for(int T=0;T<nt;T++){int o=dc.size();dc.insert(dc.end(),vd[T].begin(),vd[T].end());for(auto q:vtg[T]){q.a+=o;q.b+=o;q.c+=o;tg.push_back(q);}}
 // bản đồ bóng
 sm.assign(SM*SM,-1e9f);int B=nt*4;
 #pragma omp parallel for schedule(dynamic,1)
 for(int b=0;b<B;b++){int y0=SM*b/B,y1=SM*(b+1)/B;for(auto&vv:vs)for(auto&q:vv){float X[3],Y[3],Z[3];for(int e=0;e<3;e++){V r=q[e]-sC;X[e]=(dot(r,sX)/SR*.5f+.5f)*SM;Y[e]=(dot(r,sY)/SR*.5f+.5f)*SM;Z[e]=dot(r,sZ);}
   int ya=max(y0,(int)ceilf(min({Y[0],Y[1],Y[2]})-.5f)),yb=min(y1-1,(int)floorf(max({Y[0],Y[1],Y[2]})-.5f));if(ya>yb)continue;int xa=max(0,(int)ceilf(min({X[0],X[1],X[2]})-.5f)),xb=min(SM-1,(int)floorf(max({X[0],X[1],X[2]})-.5f));if(xa>xb)continue;
   float S=(X[1]-X[0])*(Y[2]-Y[0])-(Y[1]-Y[0])*(X[2]-X[0]);if(fabsf(S)<1e-6f)continue;float iS=1/S;for(int y=ya;y<=yb;y++)for(int x=xa;x<=xb;x++){float px=x+.5f,py=y+.5f;float b1=((px-X[0])*(Y[2]-Y[0])-(py-Y[0])*(X[2]-X[0]))*iS,b2=((X[1]-X[0])*(py-Y[0])-(Y[1]-Y[0])*(px-X[0]))*iS;if(b1<0||b2<0||b1+b2>1)continue;float z=Z[0]+b1*(Z[1]-Z[0])+b2*(Z[2]-Z[0]);float&m=sm[y*SM+x];if(z>m)m=z;}}}
}
static float bongDo(V p,V n){V q=p+n*.03f-sC;float X=(dot(q,sX)/SR*.5f+.5f)*SM-.5f,Y=(dot(q,sY)/SR*.5f+.5f)*SM-.5f,z=dot(q,sZ)+.03f;if(X<3||Y<3||X>SM-4||Y>SM-4)return 1;int i=(int)X,j=(int)Y;float a=X-i,b=Y-j,s=0;
 float wx[4]={1-a,1,1,a},wy[4]={1-b,1,1,b};for(int v=0;v<4;v++)for(int u=0;u<4;u++)s+=wx[u]*wy[v]*(sm[(j+v-1)*SM+i+u-1]<z);s/=9;float mep=max(fabsf(X/SM-.5f),fabsf(Y/SM-.5f))*2;return tronf(s,1,em(.86f,.98f,mep));}

static void quet(){ // điền bộ đệm nhìn thấy
 cc.resize(tg.size());sau.assign((size_t)W*H*4,0);ten.assign((size_t)W*H*4,0);
 #pragma omp parallel for
 for(int i=0;i<(int)tg.size();i++){Dc&a=dc[tg[i].a],&b=dc[tg[i].b],&c=dc[tg[i].c];float*e=cc[i].e;e[0]=b.y-c.y;e[1]=c.x-b.x;e[2]=b.x*c.y-c.x*b.y;e[3]=c.y-a.y;e[4]=a.x-c.x;e[5]=c.x*a.y-a.x*c.y;e[6]=a.y-b.y;e[7]=b.x-a.x;e[8]=a.x*b.y-b.x*a.y;cc[i].iA=1/((b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x));}
 int B=omp_get_max_threads()*6;vector<vector<int>>gio(B);for(int i=0;i<(int)tg.size();i++){Dc&a=dc[tg[i].a],&b=dc[tg[i].b],&c=dc[tg[i].c];float y0=min({a.y,b.y,c.y}),y1=max({a.y,b.y,c.y});if(y1<0||y0>=H||max({a.x,b.x,c.x})<0||min({a.x,b.x,c.x})>=W)continue;int p=max(0,(int)(kep(y0-1,0,H-1)*B/H)),q=min(B-1,(int)(kep(y1+1,0,H-1)*B/H));for(int k=max(0,p-1);k<=min(B-1,q+1);k++)gio[k].push_back(i);}
 #pragma omp parallel for schedule(dynamic,1)
 for(int b=0;b<B;b++){int Y0=H*b/B,Y1=H*(b+1)/B;for(int i:gio[b]){Dc&a=dc[tg[i].a],&q=dc[tg[i].b],&c=dc[tg[i].c];const float*e=cc[i].e;float iA=cc[i].iA;
   int ya=max(Y0,(int)floorf(kep(min({a.y,q.y,c.y}),0,H))),yb=min(Y1-1,(int)floorf(kep(max({a.y,q.y,c.y}),0,H)));int xa=max(0,(int)floorf(kep(min({a.x,q.x,c.x}),0,W))),xb=min(W-1,(int)floorf(kep(max({a.x,q.x,c.x}),0,W)));
   float za=a.iw*iA,zb=q.iw*iA,zc=c.iw*iA;
   for(int y=ya;y<=yb;y++){ // khoảng x cho cả hàng
    float lo=xa,hi=xb+1;for(int k=0;k<3;k++){float A=e[3*k],Bv=max(e[3*k+1]*y,e[3*k+1]*(y+1))+e[3*k+2];if(A>1e-9f)lo=max(lo,-Bv/A-1);else if(A<-1e-9f)hi=min(hi,-Bv/A+1);else if(Bv<0)hi=-1;}
    int x0=max(xa,(int)lo),x1=min(xb,(int)hi);size_t o=((size_t)y*W+x0)*4;for(int x=x0;x<=x1;x++,o+=4)for(int s=0;s<4;s++){float px=x+MX[s],py=y+MY[s];float w0=e[0]*px+e[1]*py+e[2],w1=e[3]*px+e[4]*py+e[5],w2=e[6]*px+e[7]*py+e[8];if(w0<0||w1<0||w2<0)continue;float z=w0*za+w1*zb+w2*zc;if(z>sau[o+s]){sau[o+s]=z;ten[o+s]=i+1;}}}}}
}
// ---------- trời ----------
static V troi(V d){float h=d.y;V m=h>0?tron(mt(3),mt(0),powf(kep(h*1.5f),.7f)):tron(mt(3),mt(6),em(0,-.25f,h));V n=mt(15);float s=max(0.f,dot(d,n));m+=mt(12)*(.10f*powf(s,6)+.35f*powf(s,90));
 if(D.mt[33]>0&&h>.015f){float k=1/(h+.12f);float a=nh(1,d.x*k*.10f+C.t*.0025f,d.z*k*.10f,1)*.65f+nh(0,d.x*k*.22f+C.t*.004f,d.z*k*.22f,1)*.35f;float u=em(.50f,.70f,a)*D.mt[33]*em(.015f,.16f,h);m=tron(m,tron(mt(3),{1,1,1},.75f),u);}
 if(D.mt[34]>0){float u=atan2f(d.x,d.z)*60,v=asinf(kep(h,-1,1))*60;int i=floorf(u),j=floorf(v);float r=bam(i,j,5);if(r>.93f){float X=u-i-.2f-.6f*bam(i,j,6),Y=v-j-.2f-.6f*bam(i,j,7);float q=exp(-(X*X+Y*Y)*190*(1.3f-bam(i,j,8)));m+=V{1,.95f,.85f}*(q*D.mt[34]*(.6f+.4f*sinf(C.t*3+r*900)));}}
 if(D.mt[35]>0){V c=chuan({.25f,.05f,1});float a=acosf(kep(dot(d,c),-1,1));float u=(a-.50f)/.10f;if(u>0&&u<1&&h>0){auto g=[&](float x){return max(0.f,1-fabsf(u-x)*3.2f);};V q{g(.95f)+g(.1f)*.5f+g(.72f)*.8f,g(.62f)+g(.4f)*.6f,g(.2f)+g(.05f)*.6f};m+=q*(.26f*D.mt[35]*em(0,.15f,u)*em(1,.85f,u)*em(0,.1f,h));}}
 return m;}
// ---------- mặt nhân vật ----------
// v: 0 mắt T,1 mắt P,2 mày T,3 mày P,4 nghiêng mày,5 cười,6 há,7 bè,8 tròn,9 răng,10 lưỡi,11 nhìn x,12 nhìn y,13 mắt cười,14 má hồng,15 mồ hôi,16 nước mắt,17 con ngươi,18 lệch miệng,19 kính,20-22 màu kính,23-25 màu mắt,26 mi,27 gân giận
static float doan(float x,float y,float ax,float ay,float bx,float by){float vx=bx-ax,vy=by-ay,u=kep(((x-ax)*vx+(y-ay)*vy)/(vx*vx+vy*vy));return hypotf(x-ax-vx*u,y-ay-vy*u);}
static V veMat(float x,float y,V da,const Mat&M,float aa){const float*v=M.v;auto phu=[&](V&m,V c,float d,float k=1){m=tron(m,c,kep(.5f-d/aa)*k);};V m=da;const V DEN{.035f,.018f,.022f};
 for(int s=-1;s<2;s+=2){float X=x-s*.56f,Y=y+.20f;phu(m,{.95f,.30f,.32f},hypotf(X,Y*1.35f)-.145f,.55f*v[14]);}
 for(int s=-1;s<2;s+=2){int q=s>0;float mo=kep(v[q],0,1.35f),X=x-s*.37f,Y=y-.10f,c=v[13];
  if(c<.5f){float rx=.165f,ry=.235f*mo;if(mo>.12f){float d=(hypotf(X/rx,Y/ry)-1)*min(rx,ry);V t{1,1,1};float ix=X-v[11]*.06f,iy=Y-v[12]*.07f,rr=.118f*v[17];float di=hypotf(ix,iy*.92f)-rr;V mm{v[23],v[24],v[25]};phu(t,mm,di);phu(t,tron(mm,{1,1,1},.35f),hypotf(ix,iy+.035f)-rr*.62f);phu(t,DEN,hypotf(ix,iy)-rr*.52f);phu(t,{1,1,1},hypotf(ix+.045f,iy-.055f)-.034f);phu(t,{1,1,1},hypotf(ix-.04f,iy+.05f)-.016f);t=t*(1-.25f*em(.05f,.2f,Y/max(ry,.01f)-.55f));phu(m,DEN,d-.022f);phu(m,t,d);}
   float ym=Y-ry*sqrtf(max(0.f,1-X*X/(rx*rx)))*(mo>.12f);if(fabsf(X)<rx*1.02f)phu(m,DEN,fabsf(ym)-.030f);if(v[26]>0)for(int k=0;k<3;k++){float a=(.35f+.42f*k)*1.f;float bx=s*rx*cosf(a),by=ry*sinf(a);phu(m,DEN,doan(X,Y,bx,by,bx+s*.065f*cosf(a*.8f),by+.055f)-.014f);}}
  else{float R=.17f,d=fabsf(hypotf(X,(Y+.06f)*1.05f)-R)-.030f;if(Y>-.07f)phu(m,DEN,d);}
  float my=.46f+.13f*v[2+q],ng=-v[4]*s;phu(m,{.07f,.04f,.05f},doan(x,y,s*.37f-.15f,my+.15f*ng*-1,s*.37f+.15f,my+.15f*ng)-.036f);}
 {float r=.265f*(1+.34f*v[7]-.52f*v[8]),X=x-.07f*v[18],u=X/r,yc=-.50f+.02f*v[5],cung=.15f*v[5];float h=.36f*v[6]*(1+.12f*v[8]);if(fabsf(u)<1.25f){float kk=sqrtf(max(0.f,1-u*u)),giua=yc+cung*(u*u-.45f)+.06f*v[18]*u,tr=giua+h*(.30f+.25f*v[8])*kk,du=giua-h*(.78f-.10f*v[8])*kk;
   float doc=sqrtf(1+kep(4*cung*cung*u*u/(r*r)+h*h*u*u/(r*r*max(.08f,1-u*u)),0,24));if(h>.02f){float d=max(max(y-tr,du-y)/doc,(fabsf(u)-1)*r);V t{.26f,.035f,.045f};t=t*(1-.45f*em(0,h,tr-y));float cr=.085f+.05f*v[9];if(h>.05f||v[9]>.2f)phu(t,{.98f,.97f,.94f},(tr-cr-y)*-1*-1,1);float ly=du+.07f+.10f*v[10];phu(t,{.90f,.30f,.33f},(hypotf(X/(r*.72f),(y-du+.02f)/(.11f+.12f*v[10]+.15f*h))-1)*.1f);(void)ly;phu(m,{.33f,.08f,.08f},d-.022f);phu(m,t,d);}
   else if(fabsf(u)<1)phu(m,{.30f,.07f,.07f},fabsf(y-giua)/doc-.026f);}}
 if(v[15]>0){float X=x-.80f,Y=y-.50f+.28f*(1-v[15]);float d=Y<0?hypotf(X,Y)-.07f:fabsf(X)*.9f+Y*.42f-.07f;phu(m,{.45f,.78f,1},d,.95f);}
 if(v[16]>0)for(int s=-1;s<2;s+=2){float X=x-s*.44f-.02f*sinf(y*9+C.t*5);if(y<-.05f&&y>-.05f-1.0f*v[16])phu(m,{.55f,.82f,1},fabsf(X)-.055f,.85f);}
 if(v[27]>0){float X=x-.66f,Y=y-.70f;float d=min(fabsf(fabsf(X)-.05f),fabsf(fabsf(Y)-.05f));if(max(fabsf(X),fabsf(Y))<.13f&&max(fabsf(X),fabsf(Y))>.05f)phu(m,{.85f,.08f,.08f},d-.018f,v[27]);}
 if(v[19]>0){V k{v[20],v[21],v[22]};for(int s=-1;s<2;s+=2){float d=hypotf(x-s*.38f,y-.09f)-.30f;if(d<0){float bo=kep((x-s*.38f)*.9f+(y-.09f)*1.3f+.5f);m=tron(m,tron(k,{1,1,1},.30f*bo),.40f);float q=(x-s*.38f)+(y-.09f)*.8f+.10f-.35f*v[11];m=tron(m,{1,1,1},.30f*em(.05f,.0f,fabsf(q)-.03f)*em(0,-.04f,d));}phu(m,{.55f,.36f,.13f},fabsf(d)-.030f);}phu(m,{.55f,.36f,.13f},doan(x,y,-.09f,.14f,.09f,.14f)-.026f);}
 return m;}
// ---------- tô màu ----------
struct Mau{V c;float phat;};
static inline bool hong(float f){uint32_t u;memcpy(&u,&f,4);return(u&0x7f800000u)==0x7f800000u;}   // NaN/vô cực, đọc bit vì -ffast-math bỏ qua isnan
static Mau to(int id,float px,float py,float ao){const Tg&t=tg[id];const float*e=cc[id].e;float iA=cc[id].iA;float w0=(e[0]*px+e[1]*py+e[2])*iA,w1=(e[3]*px+e[4]*py+e[5])*iA,w2=1-w0-w1;w0=max(w0,0.f);w1=max(w1,0.f);w2=max(w2,0.f);const Dc&a=dc[t.a],&b=dc[t.b],&c=dc[t.c];w0*=a.iw;w1*=b.iw;w2*=c.iw;float S=1/(w0+w1+w2);w0*=S;w1*=S;w2*=S;
 V P=a.p*w0+b.p*w1+c.p*w2,N=chuan(a.n*w0+b.n*w1+c.n*w2),O=a.o*w0+b.o*w1+c.o*w2;const Khoi&k=kh[t.k];V m{k.c[0],k.c[1],k.c[2]};V nhin=ce-P;float xa=sqrtf(dot(nhin,nhin));nhin=nhin*(1/xa);int vl=(int)k.vl;float bongg=.22f,mu=26,phat=0,vien=.16f;float aaW=xa/tieu;
 float suong=em(D.mt[30],D.mt[31],xa);
 if(vl==LONG){float l=kep(log2f(max(1.f,aaW*26.f)),0,5),T=C.t;float u=P.x*.045f,v=P.z*.045f;float q1=nh(1,u*.6f+T*.006f,v*.6f-T*.01f,l),q2=nh(1,u*.6f-T*.008f+.37f,v*.6f+T*.005f,l);float n=nh(0,u+(q1-.5f)*.5f+T*.012f,v+(q2-.5f)*.5f,l)*.6f+nh(0,u*1.9f-T*.014f,v*1.9f+(q1-.5f)*.4f,l)*.4f;int ki=(int)D.mt[36];V o;
  if(ki==0){float g=kep(1-fabsf(n-.5f)*7.5f);o=tron(mt(21),mt(24),em(.28f,.66f,n));o=tron(o,mt(27),g*g*.9f);phat=(.25f+.75f*g)*D.mt[32];}          // dung nham, chất phát sáng
  else if(ki==1){float g=em(.60f,.70f,n);o=tron(mt(21),mt(24),em(.3f,.62f,n));float fr=powf(1-kep(nhin.y),4);o=tron(o,mt(3),.55f*fr);o=tron(o,mt(27),g*.55f);phat=.1f*D.mt[32];float sp=powf(kep(dot(chuan(V{(q1-.5f)*.9f,1,(q2-.5f)*.9f}),chuan(nhin+mt(15)))),140);o+=mt(12)*sp*.8f;} // nước, trà sữa
  else{float g=em(.35f,.72f,n);o=tron(mt(21),mt(27),g);phat=.05f;}                                                                                     // mây, sương
  o=tron(o,mt(9),suong);return{o,phat*(1-suong)};}
 if(vl==SANG){V o=m*(1+k.ex[0]);return{tron(o,mt(9),suong*.6f),.5f+k.ex[0]};}
 if(vl==SAN){if(N.y>.6f){float s=k.ex[0]>0?k.ex[0]:1;V L=tron(m,{1,1,1},.38f);float X=P.x/s,Z=P.z/s;float fx=X-floorf(X),fz=Z-floorf(Z);bool ch=((int)floorf(X)+(int)floorf(Z))&1;V o=ch?m:tron(m,{1,1,1},.13f);float dm=min(min(fx,1-fx),min(fz,1-fz))*s;o=tron(o,L,em(.022f+aaW,.012f,dm)*.7f*em(26,10,xa));float bx=(1-fabsf(O.x))*k.s[0],bz=(1-fabsf(O.z))*k.s[2];float d=min(bx,bz);o=tron(o,{.96f,.96f,.96f},em(.03f+aaW,.02f,fabsf(d-.13f))*.85f);m=o;}bongg=.30f;}
 else if(vl==SOC){float u=(k.ex[1]>.5f?O.y:O.x)*k.ex[0];if(u-floorf(u)>.5f)m={.95f,.95f,.95f};}
 else if(vl==MATVL){bongg=.10f;if(O.z>.55f){float d=fabsf(O.x),h=fabsf(O.y);if(d<1&&h<1)m=veMat(O.x,O.y,m,mats[(int)k.ex[0]],max(.012f,2.2f*aaW/max(.05f,k.s[0])));}}
 else if(vl==KIMLOAI){bongg=.9f;mu=60;V r=N*(2*dot(N,nhin))-nhin;float q=.5f+.5f*r.y;m=m*(.55f+.75f*em(.25f,.9f,q)+.25f*em(.08f,0,fabsf(q-.42f)));}
 else if(vl==BANG){if(O.z>.9f||(k.ex[1]>.5f&&O.z<-.9f)){const Anh&A=anhs[(int)k.ex[0]];float u=(O.z>0?O.x:-O.x)*.5f+.5f,v=.5f-O.y*.5f;float X=kep(u,0,.9999f)*(A.w-1),Y=kep(v,0,.9999f)*(A.h-1);int i=X,j=Y;float fx=X-i,fy=Y-j;V q{0,0,0};for(int s=0;s<4;s++){const uint8_t*p=&A.d[((j+(s>>1))*A.w+i+(s&1))*3];float w=((s&1)?fx:1-fx)*((s>>1)?fy:1-fy);q+=V{p[0]/255.f,p[1]/255.f,p[2]/255.f}*w;}m=q*q;phat=.10f;}}
 else if(vl==DAANH){bongg=.8f;mu=90;float fr=powf(1-kep(dot(N,nhin)),2.2f);m=tron(m,{1,1,1},.22f+.55f*fr);phat=.10f+.18f*fr;}
 else if(vl==TOC){bongg=.05f;float q=dot(N,chuan(nhin+mt(15)+V{0,.6f,0}));m+=V{.20f,.16f,.20f}*em(.10f,0,fabsf(q-.80f));}
 else if(vl==VAI){bongg=.07f;vien=.24f;if(k.ex[0]>0){float u=atan2f(O.x,O.z)*6,v=O.y*3.5f;float X=u-floorf(u)-.5f,Y=v-floorf(v)-.5f;m=tron(m,{1,1,1},em(.16f,.10f,hypotf(X,Y))*k.ex[0]);}}
 else if(vl==DAT){bongg=.04f;m=m*(.86f+.28f*nh(0,(P.x+P.y*.6f)*.11f,(P.z-P.y*.5f)*.11f,0));}
 V L=mt(15);float nl=dot(N,L),kt=em(-.12f,.95f,nl),sh=nl>-.1f?bongDo(P,N):0;V moi=tron(mt(18)*V{.72f,.70f,.80f},mt(18)*V{1.06f,1.06f,1.08f},.5f+.5f*N.y)*ao;
 if(D.mt[32]>.3f){float q=em(5.5f,0,P.y-C.mucLong)*kep(.55f-.55f*N.y);moi+=mt(24)*(q*.55f*D.mt[32]);}
 V o=m*(moi+mt(12)*(kt*sh));V h=chuan(L+nhin);o+=mt(12)*(bongg*powf(kep(dot(N,h)),mu)*sh*(mu>50?1.2f:.8f));o+=tron(mt(3),{1,1,1},.3f)*(vien*powf(1-kep(dot(N,nhin)),3.2f)*(.4f+.6f*ao));
 if(vl!=MATVL)o+=m*phat;return{tron(o,mt(9),suong),phat*.25f};}

static void mot(vector<uint8_t>&ra){
 cz=chuan(V{C.nham[0]-C.mat[0],C.nham[1]-C.mat[1],C.nham[2]-C.mat[2]});ce={C.mat[0],C.mat[1],C.mat[2]};cx=chuan(cross({0,1,0},cz))*-1;cy=cross(cx,cz);if(cy.y<0){cy=cy*-1;}cx=cross(cz,cy);{float a=C.nghieng;V q=cx*cosf(a)+cy*sinf(a);cy=cy*cosf(a)-cx*sinf(a);cx=q;}
 tieu=H*.5f/tanf(C.fov*float(M_PI)/360);sZ=chuan(mt(15));sX=chuan(cross({0,0,1},sZ));sY=cross(sZ,sX);{V f{C.bong[0],C.bong[1],C.bong[2]};float o=2*SR/SM;float a=floorf(dot(f,sX)/o)*o,b=floorf(dot(f,sY)/o)*o;sC=sX*a+sY*b+sZ*dot(f,sZ);}
 chuanBi();quet();
 // che khuất: so độ sâu lân cận ở nửa cỡ
 int w2=W/2,h2=H/2;vector<float>ao(w2*h2,1),a2(w2*h2);
 #pragma omp parallel for
 for(int y=0;y<h2;y++)for(int x=0;x<w2;x++){float z=sau[((size_t)2*y*W+2*x)*4];if(z<=0)continue;float R=kep(.42f*tieu*z*.5f,2,46),d=1/z,s=0;float g0=bam(x&3,y&3,3)*6.283f;for(int i=0;i<7;i++){float g=g0+i*2.4f,r=R*sqrtf((i+.6f)/7);int X=x+(int)(r*cosf(g)),Y=y+(int)(r*sinf(g));if(X<0||Y<0||X>=w2||Y>=h2)continue;float q=sau[((size_t)2*Y*W+2*X)*4];if(q<=0)continue;float dd=d-1/q;s+=em(.02f,.14f,dd)*em(1.0f,.35f,dd);}ao[y*w2+x]=1-.62f*kep(s/4.5f);}
 for(int l=0;l<2;l++){auto&s=l?a2:ao;auto&t=l?ao:a2;
  #pragma omp parallel for
  for(int y=0;y<h2;y++)for(int x=0;x<w2;x++){float z=sau[((size_t)2*y*W+2*x)*4],q=0,w=0;for(int i=-2;i<3;i++){int X=l?x:min(w2-1,max(0,x+i)),Y=l?min(h2-1,max(0,y+i)):y;float z2=sau[((size_t)2*Y*W+2*X)*4];float k=fabsf(z2-z)<z*.06f?1:.02f;q+=s[Y*w2+X]*k;w+=k;}t[y*w2+x]=q/w;}}
 vector<V>nen((size_t)W*H);vector<float>pt((size_t)W*H);const bool trong=D.mt[38]>0;vector<uint8_t>phu(trong?(size_t)W*H:0);
 #pragma omp parallel for schedule(dynamic,8)
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){const uint32_t*q=&ten[((size_t)y*W+x)*4];float o=ao[min(h2-1,y/2)*w2+min(w2-1,x/2)];V s{0,0,0};float f=0;auto T=[&](){V d=chuan(cz*tieu+cx*(x+.5f-W*.5f)+cy*(H*.5f-y-.5f));return troi(d);};
  if(q[0]==q[1]&&q[0]==q[2]&&q[0]==q[3]){if(q[0]){Mau m=to(q[0]-1,x+.5f,y+.5f,o);s=m.c;f=m.phat;}else s=T();}
  else for(int i=0;i<4;i++){bool co=false;int n=0;for(int j=0;j<4;j++){if(q[j]==q[i]){if(j<i)co=true;n++;}}if(co)continue;if(q[i]){Mau m=to(q[i]-1,x+MX[i],y+MY[i],o);s+=m.c*(n*.25f);f+=m.phat*n*.25f;}else s+=T()*(n*.25f);}
  if(trong){int c=!!q[0]+!!q[1]+!!q[2]+!!q[3];if(c&&c<4){V g=T();s=(s-g*((4-c)*.25f))*(4.f/c);f*=4.f/c;}if(!c)s={0,0,0};phu[(size_t)y*W+x]=(uint8_t)(c*63.75f);}
  if(hong(s.x)||hong(s.y)||hong(s.z)||hong(f)){s=T();f=0;}nen[(size_t)y*W+x]=s;pt[(size_t)y*W+x]=f;}
 // hạt: đĩa mềm, vòng, ngôi sao, khói; xếp xa trước gần sau
 {vector<pair<float,int>>tt;for(int i=0;i<(int)hat.size();i++){V r=V{hat[i].p[0],hat[i].p[1],hat[i].p[2]}-ce;float z=dot(r,cz);if(z>.25f)tt.push_back({-z,i});}sort(tt.begin(),tt.end());
  for(auto&q:tt){Hat&h=hat[q.second];float z=-q.first;V r=V{h.p[0],h.p[1],h.p[2]}-ce;float X=W*.5f+dot(r,cx)*tieu/z,Y=H*.5f-dot(r,cy)*tieu/z,R=min(h.s*tieu/z,H*.5f);int ki=(int)h.k;if(X<-R||Y<-R||X>W+R||Y>H+R)continue;V c{h.c[0],h.c[1],h.c[2]};float iz=1/z,cg=cosf(h.g),sg=sinf(h.g);
   for(int y=max(0,(int)(Y-R));y<=min(H-1,(int)(Y+R));y++)for(int x=max(0,(int)(X-R));x<=min(W-1,(int)(X+R));x++){size_t o=(size_t)y*W+x;float zz=sau[o*4+(x+y&3)];if(zz>iz)continue;float u=(x+.5f-X)/R,v=(y+.5f-Y)/R,d=sqrtf(u*u+v*v),a;if(ki==0)a=em(1,.1f,d);else if(ki==1)a=em(.18f,.05f,fabsf(d-.8f));else if(ki==2){float U=fabsf(u*cg-v*sg),Q=fabsf(u*sg+v*cg);a=em(1,.2f,(U+Q)+3.5f*sqrtf(U*Q));}else if(ki==4)a=em(1,1-min(.5f,2.5f/R),d);else a=em(1,.0f,d)*.8f;if(ki==3||ki==0){float dz=1/max(zz,1e-5f)-z;if(zz>0)a*=kep(dz/(h.s*.5f));}a*=h.a;if(a<=0||hong(a))continue;if(ki==0||ki==2){nen[o]+=c*a;pt[o]+=a*.4f;}else nen[o]=tron(nen[o],c,a);}}}
 // quầng sáng
 int w4=W/4,h4=H/4;vector<V>q(w4*h4),q2(w4*h4);
 #pragma omp parallel for
 for(int y=0;y<h4;y++)for(int x=0;x<w4;x++){V s{0,0,0};for(int j=0;j<4;j++)for(int i=0;i<4;i++){size_t o=(size_t)(y*4+j)*W+x*4+i;V c=nen[o];float l=max(c.x,max(c.y,c.z));s+=c*(kep(pt[o],0,1.5f)*.55f+.5f*em(1.0f,1.9f,l));}q[y*w4+x]=s*(1/16.f);}
 for(int b:{3,8}){for(int l=0;l<2;l++){auto&s=l?q2:q;auto&t=l?q:q2;
   #pragma omp parallel for
   for(int y=0;y<h4;y++)for(int x=0;x<w4;x++){V m{0,0,0};float w=0;for(int i=-b;i<=b;i++){int X=l?x:x+i,Y=l?y+i:y;if(X<0||Y<0||X>=w4||Y>=h4)continue;float k=expf(-2.2f*i*i/(b*b));m+=s[Y*w4+X]*k;w+=k;}t[y*w4+x]=m*(1/w);}}}
 float qs=trong?0:D.mt[37];const int kk=trong?4:3;
 #pragma omp parallel for
 for(int y=0;y<H;y++)for(int x=0;x<W;x++){size_t o=(size_t)y*W+x;V c=nen[o];float X=kep((x-1.5f)/4,0,w4-1.001f),Y=kep((y-1.5f)/4,0,h4-1.001f);int i=X,j=Y;float a=X-i,b=Y-j;c+=(tron(tron(q[j*w4+i],q[j*w4+i+1],a),tron(q[(j+1)*w4+i],q[(j+1)*w4+i+1],a),b))*qs;
  float u=(x+.5f)/W-.5f,v=(y+.5f)/H-.5f;if(!trong)c=c*(1-.34f*em(.28f,.78f,sqrtf(u*u*1.1f+v*v)));c=tron(c,{1,1,1},C.loe);c=c*(1-C.toi);
  auto g=[](float s){s=s<0?0:s;s=s<.72f?s:.72f+.28f*(1-expf(-(s-.72f)/.28f));return sqrtf(s);};float R=g(c.x),G=g(c.y),B=g(c.z),l=.3f*R+.59f*G+.11f*B;float sat=1.10f;float nx=(bam(x,y,(int)(C.t*30))-.5f)*.7f;uint8_t*p=&ra[o*kk];if(trong)p[3]=phu[o];p[0]=(uint8_t)kep((l+(R-l)*sat)*255+.5f+nx,0,255);p[1]=(uint8_t)kep((l+(G-l)*sat)*255+.5f+nx,0,255);p[2]=(uint8_t)kep((l+(B-l)*sat)*255+.5f+nx,0,255);}
}
template<class T>static bool doc(vector<T>&v,int n){v.resize(n);return n==0||fread(v.data(),sizeof(T),n,F)==(size_t)n;}
int main(int n,char**a){if(n<4||!(F=fopen(a[1],"rb"))||fread(&D,sizeof D,1,F)!=1||memcmp(D.ma,"GPV2",4)){fprintf(stderr,"dung <canh.gpv> <dau> <so>\n");return 2;}W=D.W;H=D.H;
 static_assert(sizeof(Khoi)==23*4&&sizeof(Hat)==10*4&&sizeof(CamF)==16*4);for(int i=0;i<D.nAnh;i++){Anh A;int q[2];if(fread(q,4,2,F)!=2)return 3;A.w=q[0];A.h=q[1];if(!doc(A.d,A.w*A.h*3))return 3;anhs.push_back(move(A));}
 if(!doc(tinh,D.nTinh)||!doc(vt,D.nf))return 3;taoLuoi();taoNhieu();int d=atoi(a[2]),s=atoi(a[3]);if(d<0||s<1||d+s>D.nf){fprintf(stderr,"khung ngoài tệp cảnh (có %d)\n",D.nf);return 4;}vector<uint8_t>ra((size_t)W*H*(D.mt[38]>0?4:3));
 for(int f=d;f<d+s;f++){int q[3];fseek(F,(long)vt[f],SEEK_SET);if(fread(&C,sizeof C,1,F)!=1||fread(q,4,3,F)!=3)return 3;vector<Khoi>dong;if(!doc(dong,q[0])||!doc(hat,q[1])||!doc(mats,q[2]))return 3;kh=tinh;kh.insert(kh.end(),dong.begin(),dong.end());mot(ra);if(fwrite(ra.data(),1,ra.size(),stdout)!=ra.size())return 5;}
 return 0;}
