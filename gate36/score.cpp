#include "model.hpp"
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
using namespace side;
int main(int argc,char**argv)try{
    need(argc==2,"usage: score INPUT.trace");
    uint16_t little=1;
    need(*reinterpret_cast<unsigned char*>(&little)==1,"little endian");
    ifstream in(argv[1],ios::binary|ios::ate);
    streamoff size=in.tellg();
    need(size>0 && size%sizeof(Word)==0,"file length");
    in.seekg(0);
    auto ptr=make_unique<Predictor>();
    vector<Bank> banks(33*16*5);
    array<Result,33> sums{};
    Word w{};
    for(streamoff p=0;p<size;p+=sizeof(Word)){
        need(bool(in.read(reinterpret_cast<char*>(&w),sizeof(w))),"record truncated");
        validate(w);
        sums[w.id].bits+=w.bits;
        banks[bucket(w)].add(ptr->ratios(w));
    }
    cout<<"field,symbols,contexts,bits,causal,grid,lower,upper,raw_mix,raw_back,rank_mix,rank_back\n"<<setprecision(17);
    for(int j=1;j<=32;j++){
        Result& s=sums[j];
        for(int i=j*80;i<(j+1)*80;i++)banks[i].finish(s);
        need(s.causal<=s.grid+.001&&s.grid<=s.lower+.001&&s.lower<=s.upper+.02,"order");
        cout<<j<<','<<s.symbols<<','<<s.contexts<<','<<s.bits<<','<<s.causal<<','<<s.grid<<','<<s.lower<<','<<s.upper;
        for(double x:s.individual)cout<<','<<x;
        cout<<'\n';
    }
    return 0;
}catch(const exception& e){cerr<<e.what()<<'\n';return 1;}
