// Test the production scale and sign functions and the adaptive error state.
#include <cassert>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <initializer_list>
#include <random>
#include "../gate31b/diagnostic.hpp"
namespace test {
inline int cap(int x,int v){return x<0?0:x>v?v:x;}
inline int group(int x){return x<=2?x:x<=5?3:x<=9?4:5;}
inline unsigned key(unsigned a,unsigned b,unsigned c=0,unsigned d=0){
    return ((a*601+b)*601+c)*601+d;
}
#include "../gate31/features.hpp"
#include "residual.hpp"
}
int main(){
    using namespace test;
    assert(variant32==6);
    int pairs=0,states=0;
    for(int a=-48;a<=48;a++)for(int b=-48;b<=48;b++){
        for(int k:{-11,-3,-1,1,3,11}){
            for(int n:{8,12,16})assert(share32(a,b,n)==share32(a*k,b*k,n));
            assert(side32(a,b)==side32(k*a,k*b));
            ++pairs;
        }
    }
    std::mt19937 gen(20261225);
    for(int rep=0;rep<256;rep++)for(int p=63;p>=0;p--){
        Extras a{},b{};
        a.t=int(gen()%961)-480; b.t=-a.t;
        a.rapid=int(gen()%961)-480; b.rapid=-a.rapid;
        a.yhat=int(gen()%961)-480; b.yhat=-a.yhat;
        a.xt[0]=int(gen()%31)-15; b.xt[0]=-a.xt[0];
        int y=int(gen()%31)-15;
        Residual32 left{},right{};
        left.predict(0,0,p,64,a);right.predict(1,0,p,64,b);
        assert(left.mu==-right.mu && left.sigma==right.sigma);
        assert(left.trend==right.trend && left.agreement==right.agreement);
        assert(left.scale==right.scale && left.conf==right.conf);
        left.learn(y,a.yhat);right.learn(-y,b.yhat);
        for(int i=0;i<8;i++)assert(left.model[1].w[i]==right.model[1].w[i]);
        ++states;
    }
    printf("{\"profile\":6,\"rescaled_pairs\":%d,\"reversed_updates\":%d}\n",pairs,states);
}
