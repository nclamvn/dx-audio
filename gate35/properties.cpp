// Small exhaustive and analytic checks for the fixed diagnostic model.
#include "model.hpp"
#include <random>
using namespace probe;
void close_enough(double a,double b){
    require(isfinite(a)&&isfinite(b)&&abs(a-b)<1.e-8,"different values");
}
void primitive(){
    Shape x{0,-2,4,6},y{0,3,-6,-9},z{0,3,-6,8};
    require(name(x,4,2)==name(y,4,2) && name(x,4,2)!=name(z,4,2) &&
            name(x,4,2)!=name(y,4,1),"primitive");
    Gram a,b;
    a.add(1,3);a.add(-2,1);b.add(-2,9);b.add(4,3);
    require(a.coherence()==-b.coherence()&&a.level(2,3)==b.level(-4,9),"Gram");
    // Exhaustively sum the three laws on a two-value block. For the
    // base law each zero has P=1/2, each of the 30 signed alternatives 1/60.
    for(Shape r:{Shape{0,0},Shape{1,2},Shape{-4,0},Shape{-2,2},Shape{14,15}}){
        double mass[3]{};
        for(int i=-15;i<=15;i++)for(int j=-15;j<=15;j++){
            Coef t[2];t[0].value=i;t[1].value=j;
            t[0].sign=i!=0;t[1].sign=j!=0;
            double cost=2+((i!=0)+(j!=0))*log2(30.);
            Match h;h.add(r,t,2);Vec v=h.finish(cost,2);
            for(int k=0;k<3;k++)mass[k]+=exp2(v[k+1]-cost);
        }
        for(double a:mass)close_enough(a,1.);
    }
    Shape r{2,0,-4,6};
    for(int rev=0;rev<2;rev++)for(int i:{-1,1})for(int j:{-1,1}){
        Coef t[4];
        for(int k=0;k<4;k++)t[k].value=r[rev?3-k:k]*(k%2?i:j)*3/2;
        Match h;h.add(r,t,4);require(h.ray>0,"alias lost");
        t[rev?2:1].value=1;
        Match no;no.add(r,t,4);require(no.ray==0,"support");
    }
}
void causal(){
    // Flip the unknown outcome, keeping its binary forecast fixed. The two
    // predicted masses must sum to one for every reference and decision type.
    for(int tag:{0,2,15})for(int x:{-2,0,3})for(int f:{1,1234,32768,65535}){
        Calibrator c;
        for(auto& z:c.state)z.err=4;
        double sum=0;
        for(int b:{0,1}){
            auto cc=c;
            Coef t;t.n=1;t.value=tag==15?(b?-2:2):b;
            t.words[0]=Word{uint8_t(tag),uint8_t(b),uint16_t(b?f:65536-f)};
            double gain=cc.score(0,0,Shape{x},&t,1);
            sum+=exp2(gain-loss[t.words[0].f]);
        }
        close_enough(sum,1);
    }
    Trial q(4);Line l{};
    vector<Coef> v(8);
    for(int j=0;j<8;j++)v[j].pos=577-j-(j>=2);
    q.line(0,v,l,l,l,0);
    require(q.result.count==3 && q.result.ncoef==8,"gap splitting");
}
void envelope(){
    mt19937 rand(350);
    for(int t=0;t<20;t++){
        Bank b;
        vector<Vec> rows;
        vector<double> prior(37,1./37);
        double online=0;
        for(int i=0;i<8+t;i++){
            Vec r{},linear{};
            for(int j=1;j<7;j++)r[j]=rand()%4==0?-INF:double(int(rand()%500)-300)/60.;
            b.observe(r);
            for(int j=0;j<7;j++)linear[j]=exp2(r[j]);
            rows.push_back(linear);
            int k=1;
            for(int j=1;j<7;j++)for(double w:mix)prior[k++]*=(1-w)+w*linear[j];
            double sum=accumulate(prior.begin(),prior.end(),0.);
            online+=log2(sum);
            for(double& x:prior)x/=sum;
        }
        Result o;b.finish(o);close_enough(online,o.causal);
        require(o.causal<=o.grid+1e-8 && o.grid<=o.lower+1e-8 && o.lower<=o.upper+1e-8,"order");
        // Exhaustively test all simplex vectors in multiples of 1/6.
        int count=0;Vec w{};
        auto visit=[&](auto&& self,int j,int left)->void{
            if(j<6){
                for(int h=0;h<=left;h++){w[j]=h/6.;self(self,j+1,left-h);}
                return;
            }
            w[j]=left/6.;
            double l=0;
            for(const auto& v:rows)l+=log2(inner_product(w.begin(),w.end(),v.begin(),0.));
            require(l<o.upper+1.e-8,"Jensen");
            ++count;
        };
        visit(visit,0,6);
        require(count==924,"simplex enumeration");
    }
    Bank b;Vec v{};
    for(int i=0;i<10;i++)b.observe(v);
    Result o;b.finish(o);close_enough(o.causal,0);close_enough(o.upper,0);
    Bank extreme;v[3]=1200;extreme.observe(v);Result a;extreme.finish(a);
    require(a.lower>=1199 && a.upper>=1200-1e-8,"extreme dynamic range");
}
int main(){
    init();primitive();causal();envelope();
    cout<<"OK · primitive, aliases, 5 x 961 outcomes, causal normalization, gaps, "
          "20 sequential mixtures, 18480 simplex points, null and extreme ratios\n";
}
