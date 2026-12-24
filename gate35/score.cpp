// Diagnostic trace in, statistics out. LGPL-3.0-or-later.
#include "model.hpp"
#include <memory>
using namespace probe;
int main(int argc,char**argv)try{
    require(argc==2,"usage: score INPUT.trace");
    const uint16_t endian=1;
    require(*reinterpret_cast<const unsigned char*>(&endian)==1,"little-endian only");
    init();
    ifstream in(argv[1],ios::binary|ios::ate);
    streamoff size=in.tellg();
    require(size>0 && size%4==0 && size<2147483648LL,"trace size");
    vector<Word> trace(size/4);
    in.seekg(0);
    require(bool(in.read(reinterpret_cast<char*>(trace.data()),size)),"short trace");
    const Word *cur=trace.data(),*end=cur+trace.size();
    vector<unique_ptr<Trial>> trials;
    for(int width:{4,8,16,32})trials.push_back(make_unique<Trial>(width));
    Line last[2][2]{},prev[2][2]{},left{};
    int known[2][2]{},lines=0;
    vector<Coef> y;
    while(cur<end){
        require(cur->tag==255,"line");
        int fmt=cur->y,lim=cur->f;
        ++cur;++lines;
        int ch=fmt&1,b=(fmt>>1)&1;
        require(lim<=578 && fmt<=11,"format");
        y.clear();
        int pre=lim;
        Line now{};
        while(cur<end && cur->tag!=255){
            Coef a;
            a.read(cur,end);
            require(a.pos<pre,"order");
            pre=a.pos;
            now[a.pos]=a.value;
            y.push_back(a);
        }
        for(auto& t:trials)t->line(fmt,y,last[ch][b],prev[ch][b],left,known[ch][b]);
        prev[ch][b]=last[ch][b];last[ch][b]=now;++known[ch][b];
        if(!ch)left=now;
    }
    cout<<"width,lines,groups,coeff,events,bits,hits,free_bits,rich_hits,rich_free,causal,grid,lower,upper,ray,support,sign,time,space,cross\n"<<setprecision(17);
    for(auto& t:trials){
        Result &r=t->result;
        for(auto &bank:t->bank)bank.finish(r,48);
        require(r.count>0 && r.causal<=r.grid+.001 && r.grid<=r.lower+.001 && r.lower<=r.upper+.05,"ordering");
        cout<<t->width<<','<<lines<<','<<r.count<<','<<r.ncoef<<','<<r.events<<','<<r.bits<<','
            <<r.hit<<','<<r.free<<','<<r.rich<<','<<r.rich_free<<','<<r.causal<<','<<r.grid<<','<<r.lower<<','<<r.upper;
        for(int j=1;j<E;j++)cout<<','<<r.families[j];
        cout<<'\n';
    }
    return 0;
}catch(const exception&e){cerr<<e.what()<<'\n';return 1;}
