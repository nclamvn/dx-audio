// DX-Audio Gate 3.0, LGPL-3.0-or-later.
#pragma once
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <cstring>
namespace meter {
    using U=unsigned long long;
    inline int group=0,frames=0,prefix=11;
    inline bool scan=false,fast=false;
    inline U written[10]={},scales[10]={},events[10]={},raw=0,sampled=0,peak=0;
    inline double cost[10]={},calgain[10]={};
    inline void init(int n){
        frames=n;
        const char *mode=getenv("DX_PROBE");
        if(!mode)exit(4);
        fast=!strcmp(mode,"fast");scan=fast||!strcmp(mode,"score");
        if(!scan&&strcmp(mode,"audit"))exit(4);
    }
    inline bool use(int i,int n){
        if(i<0||i>=frames||n<0){fprintf(stderr,"invalid frame %d %d %d",i,frames,n);exit(5);}
        unsigned block=i/120, start=block*120;
        int len=(frames-start<120)?(frames-start):120;
        int take=(len+9)/10;
        int shift=((block*2654435761u)>>16)%(len-take+1);
        bool keep=!fast||(i>=int(start)+shift && i<int(start)+shift+take);
        raw+=n;if(keep)sampled+=n;return keep;
    }
    inline void score(unsigned s,unsigned f){
        if(!f||f>s||s>=(1u<<29))exit(6);
        cost[group]+=std::log2(double(s)/f);
        ++events[group];scales[group]+=s;
        if(s>peak)peak=s;
    }
    struct Cal {double err=0, var=0;};
    inline Cal data[128][8][16][2][2];
    // Causal probability correction. Both sides would see the same past observations.
    inline void alternate(int cat,int region,int pr,int y,int confidence,int ms){
        Cal &c=data[cat][region][pr>>12][confidence>=3][ms!=0];
        double p=pr/65536.0;
        double q=p+p*(1-p)*c.err/(64+c.var);
        q=q<1./65536?1./65536:q>65535./65536?65535./65536:q;
        calgain[group]+=std::log2(y?q/p:(1-q)/(1-p));
        c.err+=y-p;c.var+=p*(1-p);
    }
    inline void dump(){
        fprintf(stderr,"\nGATE %d %llu %llu %llu %d\n",frames,raw,sampled,peak,prefix);
        for(int i=0;i<10;i++)fprintf(stderr,"METER %d %llu %llu %llu %.10f %.10f\n",i,written[i],events[i],scales[i],cost[i],calgain[i]);
    }
}
