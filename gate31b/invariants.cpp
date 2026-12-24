// Unit properties of the canonical keys, checked against the actual code.
#include <initializer_list>
#include "diagnostic.hpp"
#include <cstdio>
#include <cassert>
int main(){
    int p=0,r=0,e=0;
    for(int x=-5;x<=5;++x)for(int y=-5;y<=5;++y)for(int z=-5;z<=5;++z){
        auto a=lab::polarity(x,y,z),b=lab::polarity(-x,-y,-z);
        assert(a.key==b.key);
        if(x||y||z)for(int sign=0;sign<2;++sign){
            assert((sign^a.flip)==((1-sign)^b.flip));++p;
        }
        for(int u=-5;u<=5;++u)for(int k:{-7,-2,-1,1,2,7}){
            assert(lab::ratioKey(x,y,z,u)==lab::ratioKey(k*x,k*y,k*z,k*u));++r;
        }
    }
    for(int d=0;d<578;d++)for(int pattern=0;pattern<8;pattern++){
        int v[1156]={},u[1156]={};
        int x=(577-d)/3;
        for(int j=1;j<=3;j++)v[x+j]=u[x+72+j]=(pattern>>(j-1))&1;
        assert(lab::edgeKey(x,x+d+1,v)==lab::edgeKey(x+72,x+d+73,u));++e;
    }
    std::printf("{\"P\":%d,\"R\":%d,\"E\":%d}\n",p,r,e);
}
