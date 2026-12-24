// Check the exact integer features used by the new joint predictor.
#include <cassert>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include "../gate31b/diagnostic.hpp"
#include "../gate31/cost.hpp"
#include "../v2/tables.hpp"
namespace dx {
static inline int cap(int a,int b){return a<0?0:a>b?b:a;}
static inline int group(int x){return x<=2?x:x<=5?3:x<=9?4:5;}
static inline unsigned key(unsigned x,unsigned y,unsigned z=0,unsigned t=0){
 return ((x*601+y)*601+z)*601+t;
}
#include "../gate31/features.hpp"
#include "cross.hpp"
}
using dx::joint::Gram;
static unsigned state=340317;
int sample(int radius){
    state=(state*1664525u+1013904223u);
    return int((state>>8)%(2*radius+1))-radius;
}
int main(){
    Gram zero{};
    assert(zero.slope(12)==0 && zero.balance()==7 && zero.coherence()==0);
    long controls=0;
    for(int n=0;n<100000;++n){
        Gram g,h,u,r,s,z,t;
        int k=n%13;
        for(int j=0;j<k;++j){
            int a=sample(5),b=sample(5);
            g.add(a,b);h.add(2*a,3*b);u.add(b,a);r.add(-a,b);
            s.add(a,-b);z.add(-3*a,-3*b);t.add(sample(15),sample(15));
        }
        int x=sample(5);
        assert(g.coherence()==h.coherence() && g.coherence()==u.coherence());
        assert(g.coherence()==-r.coherence() && g.coherence()==-s.coherence());
        assert(g.coherence()==z.coherence() && g.balance()==z.balance());
        assert(g.slope(x)==r.slope(-x) && g.slope(x)==-s.slope(x));
        assert(t.xx<=2700 && t.yy<=2700 && t.xy*t.xy<=t.xx*t.yy);
        assert(abs(t.coherence())<=7 && abs(t.slope(15))<=480);
        assert(t.balance()>=0 && t.balance()<=14);
        ++controls;
    }
    // Future Y values at and below the cursor must never enter the predictor.
    using namespace dx;
    assert(joint::paired && joint::split);
    for(int p=575;p>=0;--p){
        Extras a{};
        joint::Pair x{},y{};
        auto &ch=series[1][0];
        for(int j=0;j<576;j++){first[j]=sample(15);ch.now[j]=sample(15);}
        x.predict(1,0,p,p&1,576,a);
        int rapid=a.rapid;
        for(int j=0;j<=p;j++)ch.now[j]=sample(15);
        y.predict(1,0,p,p&1,576,a);
        assert(x.est==y.est && x.coh==y.coh && x.bal==y.bal && rapid==a.rapid);
        for(int j=0;j<10;++j)assert(x.jx[j]==y.jx[j]);
    }
    printf("gram=%ld causal=576\n",controls);
}
