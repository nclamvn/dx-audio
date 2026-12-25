#pragma once
#include "context.hpp"
#include <limits>
namespace side {
constexpr int E=5;
using Vec=array<double,E>;
struct Counter {
    U tag=0;
    uint16_t a=0,b=0;
    void learn(int y){
        if(y)++b;else ++a;
        if(a+b>1023){a=(a+1)>>1;b=(b+1)>>1;}
    }
};
struct Weight {
    float v[K]{};
    float bias=0;
    float steps=0;
    void train(double err,const float* x,double norm,double factor){
        steps++;
        double rate=factor/(1+sqrt(steps/15000.));
        float delta=float(err*rate/(30+.10*norm));
        bias+=delta;
        for(int i=0;i<K;i++)v[i]+=x[i]*delta;
    }
};
struct Path {
    int node=1,lo=0,hi=1,depth=0;
    bool centered;
    Path(int n,bool mode):hi(n),centered(mode){}
    int split()const{
        if(centered && depth<5 && lo==(1<<depth)-1){
            int p=(1<<(depth+1))-1;
            if(p<hi)return p;
        }
        return (lo+hi)/2;
    }
    void take(int bit,int pivot){if(bit)lo=pivot;else hi=pivot;node=node*2+bit;++depth;}
};
struct Tree {
    static constexpr int S=1<<21;
    vector<Counter> table=vector<Counter>(S);
    vector<Weight> mix=vector<Weight>(1<<14);
    float ln[1025]{};
    bool centered;
    explicit Tree(bool mode):centered(mode){
        for(int i=0;i<1025;i++)ln[i]=float(log(i+.35));
    }
    // Return probabilities of one under two normalized predictors, then learn.
    template<bool train> array<double,2> step(const Word& w,const Context& x,const Path& p,int y){
        const U base=join(join(w.id,w.n),p.node);
        float logits[K];
        Counter* cells[K];
        double norm=0;
        // Hierarchical sequence of Beta priors with borrowed strength.
        double back=.5;
        for(int j=0;j<K;j++){
            U key=hash32(join(join(base,j),x.keys[j]));
            Counter& z=table[key&(S-1)];
            if(z.tag!=key)z={key,0,0};
            cells[j]=&z;logits[j]=ln[z.b]-ln[z.a];
            norm+=logits[j]*logits[j];
            if(j==0||j==1||j==2||j==10||j==18||j==27||j==31){
                double strength=j==0?1:10;
                back=(z.b+strength*back)/(z.a+z.b+strength);
            }
        }
        Weight& a=mix[w.id];
        Weight& b=mix[64+w.id*16+min(p.depth,15)];
        Weight& c=mix[640+hash32(join(join(w.id,w.ch),x.condition))%15744];
        double logit=a.bias+b.bias+c.bias+.50*logits[0]+.20*logits[1];
        for(int j=0;j<K;j++)logit+=logits[j]*(a.v[j]+b.v[j]+c.v[j]);
        double pred=1/(1+exp(-clamp(logit,-16.,16.)));
        if(train){
            double err=y-pred;
            a.train(err,logits,norm,.16);
            b.train(err,logits,norm,.18);
            c.train(err,logits,norm,.11);
            for(auto* z:cells)z->learn(y);
        }
        return {pred,back};
    }
    array<double,2> cost(const Word& w,const Context& ctx){
        int label=centered?rank_of(w.y,ctx.ref,w.n):w.y;
        array<double,2> q{1,1};
        Path p(w.n,centered);
        while(p.hi-p.lo>1){
            int s=p.split(),y=label>=s;
            auto pr=step<true>(w,ctx,p,y);
            for(int j=0;j<2;j++)q[j]*=y?pr[j]:1-pr[j];
            p.take(y,s);
        }
        need(p.lo==label && q[0]>0 && q[1]>0,"distribution");
        return {-log2(q[0]),-log2(q[1])};
    }
};
struct Predictor {
    Features history;
    Tree raw{false},residual{true};
    Vec ratios(const Word& w){
        Context h=history.before(w);
        auto a=raw.cost(w,h),b=residual.cost(w,h);
        history.learn(w,h);
        return {1.,exp2(w.bits-a[0]),exp2(w.bits-a[1]),exp2(w.bits-b[0]),exp2(w.bits-b[1])};
    }
};
// Trial grid of 1 + 4*6 + 6 = 31 fixed mixtures. Uniform prior per bank.
constexpr int M=31;
using Scores=array<double,M>;
inline Scores alternatives(const Vec& r){
    Scores z{};int k=0;z[k++]=1;
    for(int i=1;i<E;i++){
        for(double w:{1./64,.25,.50,.75,.9375,1.})z[k++]=(1-w)+w*r[i];
    }
    for(int i=1;i<E;i++)for(int j=1;j<i;j++)z[k++]=.5*(r[i]+r[j]);
    need(k==M,"grid size");return z;
}
inline double mean_gain(const double* x,int n,double maxval){
    double s=0;
    for(int j=0;j<n;j++)s+=exp2(x[j]-maxval);
    return maxval+log2(s/n);
}
struct Result {
    long long symbols=0;
    int contexts=0;
    double bits=0,causal=0,grid=0,lower=0,upper=0;
    array<double,4> individual{};
};
struct Bank {
    Scores logw{};
    vector<Vec> seq;
    void add(const Vec& r){
        for(auto v:r)need(v>0&&isfinite(v),"ratio");
        auto p=alternatives(r);
        for(int j=1;j<M;j++)logw[j]+=log2(p[j]);
        seq.push_back(r);
    }
    void finish(Result& z)const{
        if(seq.empty())return;
        z.contexts++;z.symbols+=seq.size();
        double best=*max_element(logw.begin(),logw.end());
        z.grid+=best;
        z.causal+=mean_gain(logw.data(),M,best);
        for(int i=0;i<4;i++){
            double w[7]{};
            for(int j=0;j<6;j++)w[j+1]=logw[1+6*i+j];
            z.individual[i]+=mean_gain(w,7,*max_element(w,w+7));
        }
        Vec q;q.fill(1./E);
        double lower=best,upper=numeric_limits<double>::infinity(),n=seq.size();
        for(int round=0;round<64;round++){
            Vec g{};
            double ll=0;
            for(const Vec& r:seq){
                double a=0;
                for(int j=0;j<E;j++)a+=q[j]*r[j];
                ll+=log2(a);
                for(int j=0;j<E;j++)g[j]+=r[j]/a;
            }
            double price=n*log2(*max_element(g.begin(),g.end())/n);
            lower=max(lower,ll);upper=min(upper,ll+max(0.,price));
            if(upper-lower<.02)break;
            double total=0;
            for(int j=0;j<E;j++){q[j]=max(1e-12,q[j]*g[j]/n);total+=q[j];}
            for(auto &v:q)v/=total;
        }
        need(isfinite(upper)&&lower<=upper+.002,"dual inequality");
        z.lower+=lower;z.upper+=upper;
    }
};
inline int bucket(const Word& w){return (w.id*16+w.ch)*5+min(4,lg(w.n-1)-1);}
inline void validate(const Word& w){
    need(w.id>=1&&w.id<=32 && w.n>=2&&w.n<=289 && w.y<w.n&&w.ch<16,"trace fields");
    need(isfinite(w.bits)&&w.bits>=0&&w.bits<512,"trace likelihood");
}
}
