// Small exhaustive tests independent of the MP3 panel.
#include "model.hpp"
#include <iostream>
#include <numeric>
#include <random>
using namespace side;
int main(){
    long long cases=0;
    for(int n=2;n<=289;n++){
        for(int r=0;r<n;r++){
            vector<int> index(n);
            iota(index.begin(),index.end(),0);
            stable_sort(index.begin(),index.end(),[&](int x,int y){return abs(x-r)<abs(y-r);});
            for(int i=0;i<n;i++){need(rank_of(index[i],r,n)==i,"rank inversion");cases++;}
        }
        for(int i=0;i<n;i++)for(bool residual:{false,true}){
            Path p(n,residual);
            while(p.hi-p.lo>1){
                int mid=p.split();
                need(p.lo<mid && mid<p.hi && p.depth<16,"split");
                p.take(i>=mid,mid);
            }
            need(p.lo==i,"tree");
        }
    }
    // Enumerate every next symbol from exactly the same learned state.
    Predictor start;
    Word w{4.,20,0,16,0,{6,4,4,115,3,35,100,0}};
    for(int i=0;i<1000;i++){
        w.y=(i%19==0)?i%16:4;
        start.ratios(w);
    }
    Vec sum{};
    for(int i=0;i<16;i++){
        Predictor clone=start;
        w.y=i;
        auto r=clone.ratios(w);
        for(int j=0;j<E;j++)sum[j]+=r[j]/16;
    }
    for(auto a:sum)need(abs(a-1)<1.e-10,"probability mass");
    mt19937 random(360);
    int count=0;
    for(int t=0;t<20;t++){
        Bank bank;
        array<long double,M> q{};
        q.fill(1.L/M);
        long double online=0;
        for(int i=0;i<20;i++){
            Vec r{1.,1.,1.,1.,1.};
            if(t)for(int j=1;j<E;j++)r[j]=exp2((int(random()%120)-80)/9.);
            auto grid=alternatives(r);
            for(int j=0;j<M;j++)q[j]*=grid[j];
            long double s=accumulate(q.begin(),q.end(),0.L);
            online+=log2(s);
            for(auto& v:q)v/=s;
            bank.add(r);
        }
        Result z;bank.finish(z);
        need(abs(z.causal-online)<1.e-8,"online mean");
        need(z.causal<=z.grid+1e-8 && z.grid<=z.lower+1e-8 && z.lower<=z.upper+1e-8,"gap");
        if(!t)need(abs(z.upper)<1e-8 && abs(z.causal)<1e-8,"null");
        for(int i=0;i<=10;i++)for(int j=0;i+j<=10;j++)
        for(int k=0;i+j+k<=10;k++)for(int l=0;i+j+k+l<=10;l++){
            Vec weights{i*.1,j*.1,k*.1,l*.1,(10-i-j-k-l)*.1};
            double ll=0;
            for(auto& v:bank.seq)ll+=log2(inner_product(weights.begin(),weights.end(),v.begin(),0.));
            need(ll<=z.upper+1.e-8,"upper");count++;
        }
    }
    need(count==20020,"simplex count");
    cout<<"PASS · "<<cases<<" rank checks, both trees, 5 distributions, 20 online mixtures and "<<count<<" simplex points\n";
}
