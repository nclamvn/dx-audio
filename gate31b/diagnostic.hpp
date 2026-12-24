// V3.1b. LGPL-3.0-or-later. Hooks never consult a future coefficient.
#pragma once
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cmath>
namespace lab {
using I=long long;
inline int param(const char *k){ const char *v=getenv(k);return v?atoi(v):0; }
inline const bool observe=param("OBSERVE");
inline const bool cut=param("CUT");
inline const int variant=param("PROFILE"); // 1 P, 2 R, 3 E. Negative = matched B.
inline const bool shadow=param("SHADOW");
inline int category=0,shortblk=0,window=0;
inline I ledger[10],byblock[2][10];
struct Window {
    I bits[10],blocks,shorts,ms,signs,hit2,full2,active,peaks,mag,abserr,hitlong2,longsign,lines;
};
static const int MAXW=10000;
inline Window win[MAXW];
inline I nwin=0;
inline void block(int f,int b,int ms){
    shortblk=b;window=f/40;
    if(window<0||window>=MAXW)exit(101);
    if(window>=nwin)nwin=window+1;
    auto& w=win[window];w.blocks++;w.shorts+=b;w.ms+=ms!=0;
}
inline void bit(){
    ++ledger[category];++byblock[shortblk][category];++win[window].bits[category];
}
inline void outcome(int raw,int valmag,int t,int yhat,int rapid){
    Window& w=win[window];
    w.signs++;w.mag+=valmag;w.peaks+=valmag==15;
    int h=yhat==0?1:2*((yhat<0)==raw);
    w.hit2+=h;
    if(!shortblk){w.hitlong2+=h;w.longsign++;}
    int majority=(t>0)-(t<0)+(yhat>0)-(yhat<0)+(rapid>0)-(rapid<0);
    w.full2+=majority==0?1:2*((majority<0)==raw);
    w.active+=(yhat!=0);
    w.abserr+=abs((raw?-16:16)*valmag-yhat);
}
// Canonicalize a neighborhood and keep the missing anchor separate.
struct Polarity {int key,flip;};
inline Polarity polarity(int a,int b,int c){
    int anchor=a?a:b?b:c;
    if(!anchor)return {0,0};
    auto tr=[&](int x){return !x?0:1+((x<0)!=(anchor<0));};
    return {tr(a)*9+tr(b)*3+tr(c),anchor<0};
}
// Invariant for any common nonzero integer multiplier of the unclipped vector.
inline int ratioKey(int a,int b,int c,int d){
    a=abs(a);b=abs(b);c=abs(c);d=abs(d);
    int total=a+b+c+d;
    if(!total)return 0;
    return 1+((4*(a+b))/total)*5+(4*a)/total;
}
// Translation of both endpoints preserves the distance. The last quad is special.
inline int edgeKey(int p,int lim,const int *v){
    int d=lim-1-p;
    int mask=0;
    for(int k=1;k<=d && k<=3;k++)mask=2*mask+(v[p+k]!=0);
    return d<4?8*d+mask:32+(d<8?0:d<16?1:d<32?2:3);
}
struct Cell {
    I e,info;
    int prob(int p)const{
        const I denom=info+32LL*65536;
        I slope=e*65536/denom;
        slope=slope<-61440?-61440:slope>61440?61440:slope;
        I q=p+I(p)*(65536-p)*slope/4294967296LL;
        return int(q<1?1:q>65535?65535:q);
    }
    void learn(int p,int y){
        e+=65536*y-p;
        info+=I(p)*(65536-p)/65536;
        if(info>=4096LL*65536){e/=2;info/=2;}
    }
};
inline Cell bank[96][16][37];
inline double gain[4][2];
inline I samples[4];
struct Trial {
    int fam=0,flip=0,p=0,p0=0,q0=0,q=0;
    Cell *common=nullptr,*specific=nullptr;
    int prepare(int cat,int orig,int rel,const int *now,int pidx,int lim,const int *past){
        fam=cat>=96?0:cat>=64?1:cat<32?2:3;
        if(!fam || (!shadow && abs(variant)!=fam)){fam=0;return orig;}
        int key=0;flip=0;
        if(fam==1){
            auto a=polarity(now[pidx+1],now[pidx+2],now[pidx+3]);
            key=a.key;flip=a.key?(rel^a.flip):0;
        }else if(fam==2){
            key=ratioKey(now[pidx+1],now[pidx+2],past[pidx],past[pidx+1]);
        }else key=edgeKey(pidx,lim,now);
        p0=orig;p=flip?65536-orig:orig;
        common=&bank[cat][p0>>12][0];specific=&bank[cat][p>>12][1+key];
        q0=common->prob(p0);q=specific->prob(p);
        return shadow?orig:variant<0?q0:flip?65536-q:q;
    }
    void update(int y){
        if(!fam)return;
        if(shadow){
            samples[fam]++;
            int orig=y?p0:65536-p0;
            gain[fam][0]+=std::log2(double(y?q0:65536-q0)/orig);
            gain[fam][1]+=std::log2(double((y^flip)?q:65536-q)/orig);
        }
        common->learn(p0,y);specific->learn(p,y^flip);
    }
};
inline void dump(){
    if(!observe)return;
    fprintf(stderr,"\n");
    for(int i=0;i<10;i++)fprintf(stderr,"LEDGER %d %lld %lld %lld\n",i,ledger[i],byblock[0][i],byblock[1][i]);
    for(int i=1;i<4;i++)fprintf(stderr,"PROBE %d %lld %.9f %.9f\n",i,samples[i],gain[i][0],gain[i][1]);
    for(int i=0;i<nwin;i++){
        const auto& w=win[i];
        fprintf(stderr,"WIN %d %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld %lld",i,w.blocks,w.shorts,w.ms,w.signs,w.hit2,w.full2,w.active,w.peaks,w.mag,w.abserr,w.hitlong2,w.longsign,w.lines);
        for(int j=4;j<=7;j++)fprintf(stderr," %lld",w.bits[j]);
        fprintf(stderr,"\n");
    }
}
}
