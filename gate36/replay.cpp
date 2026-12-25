// A second accounting path. The predictor sees the descriptor, not the
// current outcome or cost. Reveal one branch only after it has forecast it.
#include "blind.hpp"
#include <iostream>
#include <fstream>
#include <iomanip>
#include <memory>
#include <numeric>
using namespace side;
struct Stream {
    array<double,31> logp{};
    long double bits=0;
    Stream(){logp.fill(-log(31.));}
    void update(const Vec& r){
        // Natural logs, normalize at every symbol. Different order from batch.
        int k=1;
        for(int j=1;j<5;j++){
            for(int h:{1,16,32,48,60,64})logp[k++]+=log(((64-h)+h*r[j])/64.);
            for(int i=1;i<j;i++)logp[k++]+=log((r[i]+r[j])/2.);
        }
        need(k==31,"prior");
        double top=*max_element(logp.begin(),logp.end());
        double sum=0;
        for(double v:logp)sum+=exp(v-top);
        double ln=top+log(sum);
        for(auto& v:logp)v-=ln;
        bits+=ln/log(2.);
    }
};
int main(int argc,char**argv)try{
    need(argc==2,"trace");
    ifstream in(argv[1],ios::binary);
    need(bool(in),"input");
    Features hist;
    Tree a(false),b(true);
    vector<Stream> states(33*16*5);
    Word rec{};
    while(in.read(reinterpret_cast<char*>(&rec),sizeof(rec))){
        validate(rec);
        Word public_info=rec;
        public_info.bits=numeric_limits<double>::quiet_NaN();
        public_info.y=65535;
        Context x=hist.before(public_info);
        Vec ratios{1,1,1,1,1};
        for(int r=0;r<2;r++){
            Tree& tree=r?b:a;
            Path p(rec.n,r!=0);
            while(p.hi-p.lo>1){
                int split=p.split();
                int next=-1;
                auto prob=tree.step(public_info,x,p,[&](){
                    int target=r?rank_of(rec.y,x.ref,rec.n):int(rec.y);
                    next=target>=split;
                    return next;
                });
                need(next!=-1,"no branch");
                for(int j=0;j<2;j++)ratios[1+2*r+j]*=next?prob[j]:1-prob[j];
                p.take(next,split);
            }
        }
        for(int j=1;j<=4;j++)ratios[j]*=exp2(rec.bits);
        states[bucket(public_info)].update(ratios);
        hist.learn(rec,x);
    }
    need(in.eof() && in.gcount()==0,"short");
    cout<<setprecision(17);
    for(int j=1;j<=32;j++){
        long double v=0;
        for(int i=j*80;i<(j+1)*80;i++)v+=states[i].bits;
        cout<<j<<' '<<v<<'\n';
    }
    return 0;
}catch(const exception& e){cerr<<e.what()<<'\n';return 1;}
