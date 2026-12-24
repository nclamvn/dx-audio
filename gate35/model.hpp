// DX-Audio V3.5: offline scoring only. No bitstream writer. LGPL-3.0-or-later.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>
#include <stdexcept>
#include <string>
#include <unordered_map>
#include <vector>
namespace probe {
using namespace std;
inline void require(bool x,const char* m){if(!x)throw runtime_error(m);}
constexpr int E=7;
using Vec=array<double,E>;
using Shape=array<int,32>;
using Line=array<int,578>;
constexpr double INF=numeric_limits<double>::infinity();
constexpr double mix[]={1./4096,1./256,1./16,1./4,1./2,15./16};
constexpr int M=sizeof(mix)/sizeof(double);
inline double lse(double a,double b){
    if(a<b)swap(a,b);
    return b==-INF?a:a+log2(1+exp2(b-a));
}
inline double loss[65536];
inline void init(){for(int i=1;i<65536;i++)loss[i]=log2(65536./i);}
struct Word {uint8_t tag,y;uint16_t f;};
static_assert(sizeof(Word)==4);
struct Coef {
    int pos=0,value=0,n=0;
    double bits=0,sign=0,nz=0;
    Word words[8]{};
    void read(const Word*& cur,const Word* end){
        require(cur<end && cur->tag==254,"position");
        int t=cur->y;pos=cur->f;++cur;
        require(pos<578 && t<=33,"header");
        int lo=0,hi=t>=32?1:t<2?1:t<4?2:t<=6?3:t<=9?5:t<=12?7:15;
        auto get=[&](int tag){
            require(cur<end && cur->tag==tag && cur->y<=1 && cur->f>0 && n<8,"decision");
            words[n++]=*cur;
            double b=loss[cur->f];
            if(tag==0)nz=b;
            if(tag==15)sign=b;
            bits+=b;return (cur++)->y;
        };
        while(lo<hi){
            int pivot=lo==0?1:lo==1?2:lo==2 && hi>=4?4:lo==4 && hi>=8?8:(lo+hi+1)/2;
            if(get(pivot-1))lo=pivot;else hi=pivot-1;
        }
        value=lo;
        if(lo && get(15))value=-lo;
    }
};
inline int gcdv(const Shape& x,int n){
    int g=0;
    for(int i=0;i<n && g!=1;i++)g=std::gcd(g,abs(x[i]));
    return g;
}
inline string name(const Shape& x,int n,int code){
    int g=gcdv(x,n),pol=0;
    string s(1,char(code));
    for(int i=0;i<n;i++){
        if(!pol && x[i])pol=x[i]>0?1:-1;
        s.push_back(char(16+(g?pol*x[i]/g:0)));
    }
    return s;
}
inline int occupancy(const Shape& x,int n){
    int a=0;
    for(int i=0;i<n;i++)a+=x[i]!=0;
    return !a?0:a==n?3:a*2<=n?1:2;
}
struct Gram {
    int a=0,b=0,c=0;
    void add(int x,int y){a+=x*x;b+=y*y;c+=x*y;}
    int coherence()const{return (!a||!b)?0:int(4LL*c*c/(a*b))*(c<0?-1:1);}
    int level(int x,int h)const{
        if(!x)return 0;
        if(!a||!b)return 1;
        int u=4*x*x*b,v=h*h*a;
        return u*4<v?2:u<v?3:u<4*v?4:5;
    }
};
// A causal relative correction of V3.3 binary probabilities.
struct Cell {
    double err=0,info=0;
    int corrected(int p)const{
        double z=clamp(err/(8+info),-.95,.95);
        return clamp(int(p+z*p*(65536.-p)/65536.+.5),1,65535);
    }
    void learn(int p,int y){
        double a=p/65536.;
        err+=y-a;info+=a*(1-a);
        if(info>128){err*=.5;info*=.5;}
    }
};
struct Calibrator {
    vector<Cell> state=vector<Cell>(3*4*3*9*6*4*3);
    double score(int r,int channel,const Shape& ref,const Coef* y,int n){
        Gram g;double gain=0;
        for(int i=0;i<n;i++){
            int x=ref[i],co=g.coherence()+4;
            int fill=(g.a>0)+2*(g.b>0);
            for(int j=0;j<y[i].n;j++){
                Word w=y[i].words[j];
                int s=w.tag==15,kind=s?2:w.tag?1:0;
                // At a sign event the magnitude was decoded, never its sign.
                int h=s?2*abs(y[i].value):2*w.tag+1;
                int q=g.level(x,h);
                int bit=w.y^(s && x<0),p=bit?w.f:65536-w.f;
                int key=((((((r*4+channel)*3+kind)*9+co)*6+q)*4+fill)*3+(p<16384?0:p<49152?1:2));
                Cell& z=state[key];
                int pr=z.corrected(p);
                gain+=loss[w.f]-loss[bit?pr:65536-pr];
                z.learn(p,bit);
            }
            g.add(x,y[i].value);
        }
        return gain;
    }
};
// Average mass over the reference, reversal, two polarity bits and all legal
// primitive amplitudes. Aliased transformations keep their summed prior.
struct Match {
    double ray=0,support=0,sign=-INF;
    int refs=0;
    void add(const Shape& x,const Coef* y,int n){
        ++refs;
        int g=gcdv(x,n),peak=0;
        for(int i=0;i<n;i++)peak=max(peak,abs(x[i]));
        int copies=peak?15*g/peak:1;
        for(int rev=0;rev<2;rev++){
            bool sup=true,prop=true;
            int basis=0,phase[2]={0,0};
            double bits=0;
            for(int i=0;i<n;i++){
                int a=x[rev?n-i-1:i],b=y[i].value;
                if(!a || !b){if(a!=b)sup=false;continue;}
                bits+=y[i].sign;
                int sign=((a<0)^(b<0))?2:1;
                phase[i&1]|=sign;
                int u=abs(a)/g;
                if(!basis)basis=abs(b)/u;
                if(u*basis!=abs(b))prop=false;
            }
            int ways=(phase[0]==3||phase[1]==3)?0:(phase[0]?1:2)*(phase[1]?1:2);
            if(sup)support+=.5;
            if(sup && prop && ways)ray+=ways/(8.*copies);
            if(ways)sign=lse(sign,bits+log2(ways/8.));
        }
    }
    Vec finish(double bits,double nz)const{
        Vec r{};
        if(refs){
            r[1]=ray?bits+log2(ray/refs):-INF;
            r[2]=support?nz+log2(support/refs):-INF;
            r[3]=sign-log2(refs);
        }
        return r;
    }
};
struct Result {
    long long count=0,ncoef=0,events=0,hit=0,rich=0;
    double bits=0,free=0,rich_free=0,causal=0,lower=0,upper=0,grid=0;
    double families[E]={};
};
// One observation is a likelihood-ratio vector, divided by its largest entry.
struct Bank {
    vector<Vec> obs;
    double offset=0;
    double score[E][M]{};
    void observe(const Vec& r){
        double hi=*max_element(r.begin(),r.end());
        require(isfinite(hi) && hi>=0,"invalid gain");
        Vec v{};
        offset+=hi;
        for(int i=0;i<E;i++){
            v[i]=exp2(r[i]-hi);
            if(i)for(int k=0;k<M;k++){
                double x=r[i];
                if(x==0)continue;
                score[i][k]+=x>900?lse(log2(1-mix[k]),x+log2(mix[k])):log2((1-mix[k])+mix[k]*exp2(x));
            }
        }
        obs.push_back(v);
    }
    void finish(Result &o,int rounds=48)const{
        if(obs.empty())return;
        double sum=0,grid=0;
        for(int i=1;i<E;i++){
            double a=0;
            for(double v:score[i]){
                a=lse(a,v);sum=lse(sum,v);grid=max(grid,v);
            }
            o.families[i]+=a-log2(M+1.);
        }
        // Sum over models with equal initial mass, posterior updates after each group.
        o.causal+=sum-log2(1.+(E-1)*M);
        o.grid+=grid;
        // For any fixed mixture u, Jensen gives
        // L(u) <= L(w)+n log2(max_j sum_i R_ij/(w.R_i)/n).
        Vec w;w.fill(1./E);
        double lower=grid,upper=INF;
        const double n=double(obs.size());
        for(int t=0;t<rounds;t++){
            Vec grad{};
            double ll=0;
            for(const Vec& r:obs){
                double v=0;
                for(int j=0;j<E;j++)v+=w[j]*r[j];
                ll+=log2(v);
                double inv=1./v;
                for(int j=0;j<E;j++)grad[j]+=inv*r[j];
            }
            double L=offset+ll;
            double gap=n*log2(*max_element(grad.begin(),grad.end())/n);
            lower=max(lower,L);
            upper=min(upper,L+max(0.,gap));
            if(upper-lower<.05)break;
            double norm=0;
            for(int j=0;j<E;j++){w[j]=max(1.e-12,w[j]*grad[j]/n);norm+=w[j];}
            for(double& v:w)v/=norm;
        }
        require(upper+.005>=lower && isfinite(upper),"dual gap");
        o.lower+=lower;o.upper+=upper;
    }
};
struct Trial {
    int width;
    array<Bank,4*2*4*4> bank;
    unordered_map<string,Shape> motifs;
    Calibrator cal;
    Result result;
    explicit Trial(int w):width(w){}
    void line(int fmt,const vector<Coef>& y,const Line& last,const Line& prev,const Line& left,int known){
        int ch=fmt&1,bl=(fmt>>1)&1,channel=ch+2*((fmt>>2)&1);
        int n=int(y.size());
        Shape adjacent{};int pre=-1,plen=0;
        for(int a=0;a<n;){
            int m=1,p=y[a].pos;
            while(m<width && a+m<n && y[a+m].pos==p-m)m++;
            Shape x{},u{},v{},l{};
            double bits=0,nz=0;
            int active=0;
            for(int j=0;j<m;j++){
                x[j]=y[a+j].value;
                active+=x[j]!=0;
                u[j]=last[p-j];v[j]=prev[p-j];l[j]=left[p-j];
                bits+=y[a+j].bits;nz+=y[a+j].nz;
                result.events+=y[a+j].n;
            }
            bool near=plen==width && pre-p==width;
            int id=(((channel*2+bl)*4+occupancy(u,m))*4+(near?occupancy(adjacent,m):0));
            Match h;
            if(near)h.add(adjacent,y.data()+a,m);
            if(known)h.add(u,y.data()+a,m);
            if(known>=2)h.add(v,y.data()+a,m);
            if(ch)h.add(l,y.data()+a,m);
            string key;
            if(near && m==width){
                key=name(adjacent,width,fmt);
                auto it=motifs.find(key);
                if(it!=motifs.end())h.add(it->second,y.data()+a,m);
            }
            Vec r=h.finish(bits,nz);
            if(known)r[4]=cal.score(0,channel,u,y.data()+a,m);
            if(near)r[5]=cal.score(1,channel,adjacent,y.data()+a,m);
            if(ch)r[6]=cal.score(2,channel,l,y.data()+a,m);
            bank[id].observe(r);
            result.count++;result.bits+=bits;result.ncoef+=m;
            if(h.ray){
                result.hit++;result.free+=bits;
                if(active>=2){result.rich++;result.rich_free+=bits;}
            }
            if(!key.empty())motifs[key]=x;
            pre=p;plen=m;adjacent=x;a+=m;
        }
    }
};
}
