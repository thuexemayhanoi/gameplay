// CPU texture rasterizer for the 09 streamer. All coordinates are on the 1024x652 plate.
// The chair, microphone, desk and keyboard are a stationary plate. Torso and head
// have separate, depth-bearing triangle meshes and pivot points.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <iostream>
#include <vector>
using namespace std;
constexpr int W=1024,H=652,N=W*H, pad=12;
float sat(float x){return clamp(x,0.f,1.f);}
float sq(float x){return x*x;}
float ease(float x){x=sat(x);return x*x*(3-2*x);}
float ramp(float a,float b,float x){return ease((x-a)/(b-a));}
float bell(float x){return expf(-x*x);}
float gauss(float x,float y,float cx,float cy,float rx,float ry){return expf(-sq((x-cx)/rx)-sq((y-cy)/ry));}
struct RGB{
    float r,g,b;
    RGB operator*(float k)const{return {r*k,g*k,b*k};}
    RGB operator+(RGB c)const{return {r+c.r,g+c.g,b+c.b};}
};
template<class T> T mix(T x,T y,float u){return x*(1-u)+y*u;}
using Image=vector<RGB>;
using Mask=vector<float>;
struct Point {float x,y;};
using Outline=vector<Point>;
static Image photo(N), torso(N), room(N), label(448*112);
static Mask bodyA(N),headA(N);
bool load(const char* file, Image& img){
    ifstream f(file,ios::binary);
    for(auto &c:img){
        unsigned char pix[3];
        if(!f.read((char*)pix,3))return false;
        c={(float)pix[0],(float)pix[1],(float)pix[2]};
    }
    return f.peek()==EOF;
}
template<class T> T sample(const vector<T>&img, float x,float y){
    x=clamp(x,0.f,W-1.001f); y=clamp(y,0.f,H-1.001f);
    int i=(int)y*W+(int)x;float a=x-(int)x,b=y-(int)y;
    return mix(mix(img[i],img[i+1],a),mix(img[i+W],img[i+W+1],a),b);
}
void fill(Mask &mask, const Outline&path,float val=1){
    for(int y=0;y<H;y++){
        vector<float> xs;
        Point a=path.back();
        for(auto b:path){
            if((a.y>y)!=(b.y>y))xs.push_back(a.x+(b.x-a.x)*(y-a.y)/(b.y-a.y));
            a=b;
        }
        sort(xs.begin(),xs.end());
        for(size_t j=1;j<xs.size();j+=2)
            for(int x=max(0,(int)ceil(xs[j-1]));x<W && x<xs[j];x++)mask[y*W+x]=val;
    }
}
void blur(Mask& m,int passes){
    Mask tmp(N);
    for(int k=0;k<passes;k++)for(int d:{1,W}){
        tmp=m;
        for(int i=W;i<N-W;i++)m[i]=.25f*(tmp[i-d]+2*tmp[i]+tmp[i+d]);
    }
}
void prepare(){
    fill(headA,{{500,120},{505,118},{511,114},{518,113},{525,89},{536,66},{546,55},{552,41},
      {557,24},{564,32},{571,16},{578,21},{581,12},{589,2},{599,14},{602,29},{607,18},{614,25},
      {630,29},{641,28},{648,20},{656,19},{672,23},{686,35},{690,40},{699,44},{717,45},
      {736,50},{746,57},{752,67},{751,74},{739,92},{748,118},{756,171},{762,200},{749,177},
      {744,204},{755,240},{740,226},{732,244},{711,223},{684,219},{651,207},{642,198},
      {635,198},{622,212},{600,224},{579,231},{562,235},{545,235},{535,232},{530,226},
      {527,214},{526,210},{520,193},{518,181},{515,168},{515,153},{509,149},{505,141},{503,124},{500,123}});
    // The back section of hair and the neck extend behind the moving jaw.
    fill(bodyA,{{550,186},{643,137},{711,105},{736,105},{753,220},{758,253},{772,294},{786,354},
      {800,405},{809,452},{829,478},{840,508},{846,532},{839,557},{872,563},{905,581},{928,599},
      {951,628},{965,656},{925,656},{908,639},{880,633},{752,619},{716,621},{703,623},{691,633},
      {682,632},{678,627},{668,628},{662,635},{652,635},{648,630},{641,628},{635,634},{625,632},
      {625,623},{617,624},{612,627},{601,625},{603,615},{610,602},{357,578},{290,571},{252,569},
      {227,581},{204,589},{179,601},{159,606},{132,605},{119,599},{114,594},{117,584},
      {131,568},{128,566},{135,551},{151,529},{155,524},{165,521},{196,514},{210,515},{229,522},
      {245,521},{263,514},{264,490},{269,476},{284,460},{294,453},{307,450},{320,452},{335,456},
      {349,433},{359,422},{381,406},{387,379},{393,370},{409,347},{402,340},{404,333},
      {412,330},{422,315},{436,293},{443,284},{452,279},{462,279},{481,285},{505,283},{521,277},
      {545,266},{550,249}});
    fill(bodyA,{{407,549},{425,528},{445,496},{455,468},{470,427},{486,464},{494,499},{490,522},{463,523},{434,533}},0);
    fill(bodyA,{{663,493},{672,463},{686,433},{690,461},{704,499},{697,518},{679,492}},0);
    blur(headA,3);blur(bodyA,4);
    torso=photo;
    for(int y=110;y<271;y++)for(int x=520;x<770;x++){
        int i=y*W+x;
        // Continue the neck, then the hair, under the earpiece.
        if(x<642 && y<243 && bodyA[i]>0){
            float xx=clamp(float(x)+(243-y)*.045f,552.f,631.f);
            RGB neck=sample(photo,xx,245+2*sin(x*.07));
            torso[i]=mix(neck*(.83f+.17f*ramp(206,246,y)),photo[i],ramp(234,243,y));
        }
        if (x>=629 && x<759 && y<256){
            float w=ramp(629,636,x)*ramp(256,244,y);
            torso[i]=mix(torso[i],sample(photo,clamp(x-4,650,742),254+3*sin(x*.21)),w);
        }
    }
    // Extend background under the silhouette by multiscale interpolation. Only
    // narrow strips are exposed. Preserve the horizontal light strip behind the hair.
    room=photo;
    vector<int> holes;
    Mask known(N,1);
    for(int i=0;i<N;i++)if(headA[i]>.001f || bodyA[i]>.001f){
        holes.push_back(i);known[i]=0;
    }
    for(int j=0;j<5;j++){
        Mask prev=known;
        for(int i=W;i<N-W;i++)if(prev[i]>.5 && min({prev[i-1],prev[i+1],prev[i-W],prev[i+W]})<.5){
            known[i]=0;holes.push_back(i);
        }
    }
    for(int i:holes){
        int x=i%W;
        room[i]=x>390? RGB{33,30,35}:RGB{176,168,168};
    }
    for(int d:{16,12,8,6,4,3,2,2,1,1,1}){
        Image prev=room;
        for(int i:holes){
            int x=i%W,y=i/W;

            int dx=min({d,x,W-1-x}),dy=min({d,y,H-1-y})*W;
            room[i]=(prev[i+dx]+prev[i-dx]+prev[i+dy]+prev[i-dy])*.25f;
        }
    }
    // Reconstruct the shelf and the continuous headrest edge locally instead of
    // allowing chair highlights to follow the face. Feather into the original plate.
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        int i=y*W+x;
        float headZone=ramp(469,493,x)*ramp(784,760,x)*ramp(278,246,y);
        if(headZone>0){
            float off=14*sinf(x*.068f)+5*sinf(.217f*x);
            float shelfX=(x<666?484.f:781.f)+off*.47f;
            float yy=y-.057f*(shelfX-x);
            RGB wood=sample(photo,shelfX,yy);
            if (x>=650 && x<=682 && y<105)wood=mix(sample(photo,483,y+.057f*(x-483)),sample(photo,783,y+.057f*(x-783)),ramp(650,682,x));
            float led=y-(44.4f-(x-460)*.057f);
            float bar=y-(123.6f-(x-465)*.033f);
            wood=mix(wood,RGB{102,72,52}+RGB{42,29,13}*bell(led/18),ramp(16,7,fabs(led)));
            wood=mix(wood,RGB{255,246,217},ramp(4.7f,2.8f,fabs(led)));
            wood=mix(wood,RGB{239,190,133},ramp(3.6f,1.3f,fabs(bar))*ramp(568,501,x));
            float side=x-523+(y-166)*.41f+.0024f*sq(max(y-184,0));
            float top=y-99-.0015f*sq(max(x-723,0));
            float edge=.5f*(top+side-sqrtf(sq(top-side)+580.f*ramp(215,152,y)));
            RGB chair=RGB{31,29,33}+RGB{23,19,20}*bell(edge/18)+RGB{155,135,124}*bell((edge-1)/2.35f);
            RGB back=mix(wood,chair,ramp(-2,1,edge));
            // Rejoin the existing chair at the left of the neck.
            if(x<554)headZone*=ramp(239,201,y)+ramp(201,239,y)*ramp(492,519,x);
            room[i]=mix(room[i],back,headZone);
        }
        // Keep skirt, keyboard and desktop fully detailed wherever the mesh is pinned.
        if(y>545 && x>237){
            float pin=ramp(552,570,y)*max(ramp(595,565,x),ramp(725,772,x))*ramp(237,298,x);
            room[i]=mix(room[i],photo[i],pin);
            if(x>574 && x<723 && y>=603){
                RGB keys=sample(photo,x-153,y-12)*.90f;
                room[i]=mix(room[i],keys,ramp(574,597,x)*ramp(723,711,x)*ramp(603,613,y)*ramp(649,636,y));
            }
        }
        // The shadow is animated separately, so erase the baked-in one as well.
        if(x<290 && y>541){
            float mat=ramp(88,111,x)*ramp(294,264,x)*ramp(544+.093f*x,548+.093f*x,y)*ramp(636,609,y)*ramp(948,925,x+y*1.10f);
            RGB color=mix(RGB{240,188,193},RGB{220,159,165},ramp(92,265,x));
            room[i]=mix(room[i],color,mat);
            if(x>214)room[i]=mix(room[i],photo[i],ramp(862,873,x+y)*ramp(211,235,x));
        }
        if(y>483 && y<581 && x>119 && x<313){
            float w=ramp(483,519,y)*ramp(558+x*.058f,538+x*.058f,y)*ramp(120,155,x)*ramp(313,255,x);
            room[i]=mix(room[i],sample(photo,clamp(x,157,244),490),w);
        }
    }
}
struct Pose {
    float t,lean,lift,pitch,yaw,roll,push,brow,happy,open,wide,round,seal,bite,tongue,hiss,mx,my,click,space,key,slide,vol;
    bool read(istream&in){
        return bool(in>>t>>lean>>lift>>pitch>>yaw>>roll>>push>>brow>>happy>>open>>wide
            >>round>>seal>>bite>>tongue>>hiss>>mx>>my>>click>>space>>key>>slide>>vol);
    }
};
struct Vertex {float x,y,u,v;};
struct Motion {
    Pose p;
    float sp,cp,sy,cy,sr,cr,sway;
    Motion(Pose q):p(q),sp(sin(q.pitch)),cp(cos(q.pitch)),sy(sin(q.yaw)),cy(cos(q.yaw)),
        sr(sin(q.roll)),cr(cos(q.roll)),sway(327*sin(q.lean)){}
    Vertex head(float x,float y)const{
        // Relief of the cranium with distinct nose, cheek, forehead and near headphone.
        float u=x-609,v=y-181;
        float z=29+79*gauss(x,y,571,144,106,132)+17*gauss(x,y,542,164,20,27)
            +27*gauss(x,y,680,168,31,48)-38*ramp(712,753,x);
        float lens=ramp(107,116,y)*ramp(168,155,y)*ramp(617,597,x);
        z=mix(z,112+.10f*(x-551),lens);
        float jaw=p.open*ramp(184,214,y)*ramp(631,567,x);
        u+=jaw*1.4f;v+=jaw*7.8f;
        v-=p.brow*4.1f*(gauss(x,y,585,116,27,7)+gauss(x,y,539,109,15,6));
        v-=1.4f*p.happy*gauss(x,y,601,178,26,14);
        // Pitch and yaw before roll. Pin at the atlas joint, then project.
        float X=cy*u+sy*z, Z=cy*z-sy*u, Y=cp*v+sp*Z;
        float scale=1+.057f*p.push+.00049f*(cp*Z-sp*v-z);
        float ribbon=ramp(696,732,x)*ramp(81,239,y);
        float loose=ribbon*(2.4f*sin(5.1f*p.t-y*.016f)+18*p.roll+1.8f*sin(p.t*8.3f));
        return {609+sway*1.05f-6*p.push+scale*(X*cr-Y*sr)+loose,
            181+pad-p.lift*.77f+4.5f*p.push+scale*(X*sr+Y*cr)+.4f*loose,x,y};
    }
    Vertex body(float x,float y)const{
        // Spine, upper arms and forearms attached at different heights.
        float spine=ramp(577,257,y), reachL=ramp(430,268,x), reachR=ramp(467,563,y)*ramp(530,623,x);
        float upper=(1-reachL)*(1-reachR);
        float turn=p.lean*.51f;
        float u=x-580,v=y-529;
        float chest=gauss(x,y,560,370,180,120);
        float X=580+u*cos(turn)-v*sin(turn),Y=529+v*cos(turn)+u*sin(turn);
        float dx=upper*(spine*(sway*.58f+(X-x)+p.push*(.042f*u-3))+.009f*chest*p.lift*u);
        float dy=upper*spine*((Y-y)-p.lift+4*p.push)-chest*p.lift*.16f;
        // Follow-through of the ponytail and sleeves.
        dx+=ramp(690,750,x)*ramp(404,240,y)*(3.2f*sin(p.t*5-y*.014f)+sway*.16f);
        dx+=ramp(285,397,x)*ramp(467,400,x)*ramp(375,480,y)*sway*.17f;
        float mouse=reachL*ramp(362,500,y);
        dx+=mouse*p.mx;
        dy+=mouse*(p.my+5*p.click*gauss(x,y,161,566,12,22));
        float tap1=gauss(x,y,611,618,14,24),tap2=gauss(x,y,635,622,13,26);
        float side=gauss(x,y,665,621,20,28);
        dx+=reachR*p.slide+1.55f*(tap1*p.space+tap2*p.key);
        dy+=reachR*(-1.8f+.24f*p.slide)+7*p.space*tap1+6.6f*p.key*tap2+2*side*p.key;
        dy+=reachR*(1.4f*p.key+1.25f*p.space-.18f*p.lift);
        return {x+dx,y+dy+pad,x,y};
    }
};
// Inner edges measured on the reference every 2px. Preserve the existing upper
// teeth and lips, but reveal a dark oral cavity and tongue behind them when speaking.
float contour(float x,const array<float,25>& a){
    float u=clamp((x-529)*.5f,0.f,23.999f);int j=int(u);
    return mix(a[j],a[j+1],u-j);
}
RGB lips(float x,float y,const Pose&p){
    static const array<float,25> top={182,182.5,183,184,185,186.6,186.9,188.6,188.5,188.2,188.2,189.8,188.7,188.9,189.9,189.5,189.6,190,190,190.2,190.6,190.9,191.1,191.4,191.6};
    static const array<float,25> bottom={182,186,190,191.2,192.6,194.2,195.1,195.6,196.3,196.9,197,196.6,197.5,197.5,197,197.1,197,196.1,196.3,195.7,194.9,194.6,194.1,193,191.6};
    float x0=552.f-2.6f*p.round,dx=x-x0;
    float scale=1+.12f*p.wide-.27f*p.round-.05f*(1-p.happy)+.04f*p.happy;
    float w=ramp(173,185,y)*ramp(230,209,y)*ramp(49,20,fabs(dx));
    float u=mix(x,552+dx/scale,w);
    float s=clamp((u-529)/48,0.f,1.f), center=4*s*(1-s);
    float v=contour(u,top),b=contour(u,bottom);
    float swing=(1-p.happy)*4.1f*(1-center)+p.round*2.7f*(1-center)-p.happy*.4f*(1-center);
    float close=ramp(.17f,.76f,p.seal);
    float da=swing+(2.f*p.seal-1.5f*p.open+p.round*.5f)*center;
    da+=close*(183+8.6f*s+2.1f*center-v);
    float jaw=sat((.09f+.63f*p.happy+.24f*p.wide+.14f*p.hiss+.07f*p.bite)*(1-p.seal)+p.open*1.6f);
    float gap=((b-v)*jaw+center*(8.0f*p.open+1.8f*p.round)*(1-p.seal))*(1-close);
    float hi=v+da,lo=hi+gap, Y=y-hi;
    float sy;
    if(y<=hi)sy=y-da*ramp(171,hi,y);
    else if(y>=lo)sy=y-(lo-b)*ramp(235,lo+2,y);
    else sy=mix(v,b,Y/max(.01f,gap));
    RGB skin=sample(photo,u,sy);
    if(Y>=-.25f && y<=lo+.25f && gap>.05f && u>529 && u<577){
        float toothH=min((b-v)*(.91f+.08f*p.wide-.32f*p.round),gap);
        RGB teeth=sample(photo,u,v+min(b-v-.45f,Y/max(.1f,toothH)*(b-v-.3f)));
        float tongue=gauss(u,y,552,lo+1.6f-2*p.tongue,15,4.2f+.12f*gap);
        RGB inside=RGB{59,19,24}+RGB{84,41,37}*tongue;
        float toothWeight=ramp(toothH+.25f,toothH-1.05f,Y);
        RGB filling=mix(inside,teeth,toothWeight)*(.79f+.21f*ramp(0,4,gap));
        skin=mix(skin,filling,ramp(-.6f,.27f,Y)*ramp(lo+.6f,lo-.55f,y));
    }
    if(gap<3.5f){
        float line=ramp(3.5f,.6f,gap)*ramp(0,.26f,center);
        skin=mix(skin,RGB{145,59,52},line*bell((Y-.5f*gap)/1.45f));
        skin=mix(skin,RGB{86,32,33},line*.68f*bell((Y-.5f*gap)/.83f));
    }
    float fall=ramp(509,526,x)*ramp(600,581,x)*ramp(170,177,y)*ramp(235,224,y);
    return mix(sample(photo,x,y),skin,fall);
}
RGB shadeHead(float u,float v,const Pose &p){
    RGB pix=sample(photo,u,v);
    if(u>507 && u<597 && v>169 && v<236)return lips(u,v,p);
    if(v>107 && v<170 && u<612){
        float glow=sat(1-sq((u-582)/22)-sq((v-144)/21))+sat(1-sq((u-523)/18)-sq((v-134)/19));
        float reflection=glow*bell((u+v*.38f+92*p.yaw+49*p.pitch-578-11*sin(p.t*2.1f))/10);
        reflection+=glow*bell((u+v*.38f+92*p.yaw+49*p.pitch-636-11*sin(p.t*2.1f))/10);
        pix=pix+RGB{22,21,15}*reflection;
    }
    return pix;
}
template<bool isHead>
void triangle(Image &out,const Pose &p,const Vertex&a,const Vertex&b,const Vertex&c){
    float ux=b.x-a.x,uy=b.y-a.y,vx=c.x-a.x,vy=c.y-a.y,det=ux*vy-uy*vx;
    if(det<=.001f)return;
    float r=1/det;
    int y0=max(0,int(ceilf(min({a.y,b.y,c.y})))),y1=min(H-1,int(floorf(max({a.y,b.y,c.y}))));
    int x0=max(0,int(ceilf(min({a.x,b.x,c.x})))),x1=min(W-1,int(floorf(max({a.x,b.x,c.x}))));
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
        float s=((x-a.x)*vy-(y-a.y)*vx)*r,t=((y-a.y)*ux-(x-a.x)*uy)*r;
        if(s<-.00001f || t<-.00001f || s+t>1.00001f)continue;
        float u=a.u+s*(b.u-a.u)+t*(c.u-a.u),v=a.v+s*(b.v-a.v)+t*(c.v-a.v);
        float alpha=sample(isHead?headA:bodyA,u,v);
        if(alpha<.001f)continue;
        RGB rgb=isHead?shadeHead(u,v,p):sample(torso,u,v);
        if(!isHead && v>188 && v<267 && u>542 && u<643){
            float shadow=237+p.pitch*97+p.roll*(u-604)+6*p.open-(u-565)*.30f;
            rgb=rgb*(1-.13f*ramp(shadow+29,shadow-6,v));
        }
        out[y*W+x]=mix(out[y*W+x],rgb,alpha);
    }
}
template<bool head>
void draw(Image&out,const Motion&anim){
    const int S=head?2:4,x0=head?486:96,x1=head?774:976,y0=head?0:96,y1=head?256:652;
    array<Vertex,W> row{},prev{};
    for(int y=y0;y<=y1;y+=S){
        for(int x=x0;x<=x1;x+=S){
            row[x]=head?anim.head(x,y):anim.body(x,y);
            if(y==y0 || x==x0)continue;
            triangle<head>(out,anim.p,prev[x-S],prev[x],row[x]);
            triangle<head>(out,anim.p,prev[x-S],row[x],row[x-S]);
        }
        swap(prev,row);
    }
}
void overlay(Image& out,const Pose&p){
    // Original name, with level bars driven by the isolated vocal envelope.
    for(int y=23;y<91;y++)for(int x=24;x<420;x++){
        int i=y*W+x;
        float mask=ramp(30.2f,28.8f,hypotf(x-clamp(x,58,386),y-55.5f));
        if(mask<.001f) continue;
        auto rgb=label[y*448+x];
        if(x>328){
            rgb=mix(rgb,label[y*448+325],ramp(328,333,x));
            for(int k=0;k<7;k++){
                float h=2.8f+p.vol*18*(1-.16f*abs(k-3))*(.81f+.19f*sin(31*p.t+2*k));
                float d=hypotf(x-(336.f+10.4f*k),max(0.f,fabs(y-55.5f)-h+2.8f));
                rgb=mix(rgb,p.vol>.06f?RGB{255,227,77}:RGB{177,168,170},ramp(3.9f,2.5f,d));
            }
        }
        out[i]=mix(out[i],rgb,mask);
    }
    // Victory confetti on the webcam, with an independent tumble for each piece.
    constexpr RGB colors[]={{255,77,109},{255,176,32},{255,225,74},{61,220,132},{51,182,255},{155,107,255}};
    auto random01=[](int i,int k){double f=sin(i*127.1+k*311.7)*43758.5453;return f-floor(f);};
    for(int i=0;i<84;i++){
        float d=p.t-17.72f-.5f*random01(i,1);
        if(d<=0 || d>2.4f)continue;
        float X=random01(i,2)*W+25*sinf(d*5+i),Y=-30+d*(204+181*random01(i,3));
        float a=cosf(d*4+i),b=sinf(d*4+i),h=1+5*fabsf(cosf(d*9+i));
        for(int y=max(0,int(Y)-12);y<=min(H-1,int(Y)+12);y++)for(int x=max(0,int(X)-12);x<=min(W-1,int(X)+12);x++){
            float u=(x-X)*a+(y-Y)*b,v=(y-Y)*a-(x-X)*b;
            float k=.89f*sat(9-fabs(u))*sat(h+.5f-fabs(v))*ramp(2.4f,2.1f,d);
            if(x>480 && x<687 && y<272)k*=.06f;
            out[y*W+x]=mix(out[y*W+x],colors[i%6],k);
        }
    }
}
vector<uint8_t> frame(const Pose &p){
    Image out(N);
    for(int y=0;y<H;y++) copy_n(&room[max(0,y-pad)*W],W,&out[y*W]);
    for(int y=556;y<643;y++)for(int x=67;x<315;x++){
        int i=y*W+x;
        float d=gauss(x,y,172+p.mx,602+pad+p.my,68,10)+.56f*gauss(x,y,215+p.mx,584+pad+p.my,45,9);
        out[i]=out[i]*(1-.37f*d);
    }
    Motion anim(p);
    draw<false>(out,anim);
    draw<true>(out,anim);
    float glow=.035f+.017f*sinf(3.1f*p.t)+.20f*bell((p.t-20.66f)/.23f)+.075f*bell((p.t-6.08f)/.19f);
    float dim=.24f*ramp(20.7f,21.04f,p.t)*ramp(21.9f,21.49f,p.t);
    for(int y=0;y<H;y++){
        float a=glow*sq(y/652.f);
        for(int x=0;x<W;x++){
            auto &px=out[y*W+x];
            px=RGB{px.r+(255-px.r)*a,px.g+(255-px.g)*a*.4f,px.b+(255-px.b)*a*.18f};
            if(dim>0)px=mix(px,RGB{28,20,58},dim);
        }
    }
    overlay(out,p);
    vector<uint8_t> bytes(3*N);
    for(int i=0;i<N;i++){
        auto byte=[](float v){return uint8_t(clamp(v+.5f,0.f,255.f));};
        const RGB &c=out[i];bytes[3*i]=byte(c.r);bytes[3*i+1]=byte(c.g);bytes[3*i+2]=byte(c.b);
    }
    return bytes;
}
int main(int argc,char**argv){
    if(argc!=4 || !load(argv[1],photo) || !load(argv[2],label)){
        cerr<<"usage: streamer plate.rgb name.rgb performance.txt\n";return 2;
    }
    ifstream f(argv[3]);Pose p;vector<Pose> script;
    while(p.read(f))script.push_back(p);
    if(script.empty() || !f.eof()){cerr<<"Bad cues\n";return 3;}
    prepare();
    // Bound work in flight, and always write frames in PTS order.
    for(int start=0;start<int(script.size());start+=8){
        vector<vector<uint8_t>> batch(min(8,int(script.size())-start));
        #pragma omp parallel for schedule(static)
        for(int j=0;j<int(batch.size());j++)batch[j]=frame(script[start+j]);
        for(auto &pixels:batch)if(fwrite(pixels.data(),1,pixels.size(),stdout)!=pixels.size())return 4;
    }
}
