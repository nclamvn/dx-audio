#include <cassert>
#include <cstring>
#include <cstdlib>
#include <cstdio>
#include <cmath>
#include <cstdint>
#include "../gate31b/diagnostic.hpp"
#include "../gate31/cost.hpp"
#include "../v2/tables.hpp"
namespace dx {
static inline int cap(int x,int v){return x<0?0:x>v?v:x;}
static inline int group(int x){return x<=2?x:x<=5?3:x<=9?4:5;}
static inline unsigned key(unsigned x,unsigned y,unsigned z=0,unsigned t=0){return ((x*601+y)*601+z)*601+t;}
#include "../gate31/features.hpp"
#include "../gate32/residual.hpp"
#include "switch.hpp"
}
int main(){
    using namespace dx::sw;
    int e=0;
    for(int f=1;f<=65536;f++){
        double exact=std::log2(65536./f)*Q;
        assert(std::abs(costs.bits[f]-exact)<=1.00001);
        if(f>1)assert(costs.bits[f]<=costs.bits[f-1]);
        if(f<65536)assert(inv[f]>=1 && inv[f]<=6144);
    }
    Gate gate1{};
    assert(gate1.weight()==0);
    gate1.add(Q);assert(gate1.weight()==128);
    gate1.add(Q);assert(gate1.weight()==256);
    gate1.add(-3*Q);assert(gate1.weight()==0);
    for(int d=-32*Q;d<=32*Q;d++){
        gate1.credit=d;int w=gate1.weight();
        assert(w>=0 && w<=256);
        if(d<=0)assert(w==0);
        if(d>=2*Q)assert(w==256);
        int p=1+((d+32*Q)%65535),q=65536-p;
        int r=p+(q-p)*w/256;
        assert((r>=p && r<=q)||(r<=p && r>=q));
        gate1.add(65535);assert(gate1.credit<=32*Q);
        gate1.credit=d;gate1.add(-65535);assert(gate1.credit>=-32*Q);
        ++e;
    }
    std::printf("costs=65536 credits=%d\n",e);
}
