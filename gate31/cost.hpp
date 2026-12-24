// Model-only path. Never change the arithmetic interval or write a coded bit.
#pragma once
#include <cmath>
#include <cstdio>
#include <cstdlib>
namespace cost31 {
    inline const bool scan=getenv("DX31_SCORE")!=nullptr;
    inline unsigned peak=0,prefix=0;
    inline unsigned long long scales=0;
    inline double bits=0;
    inline void score(unsigned s,unsigned f){
        if(!f || f>s || s>=(1u<<29))exit(6);
        if(s>peak)peak=s;
        scales+=s;bits+=std::log2(double(s)/f);
    }
    inline void done(){
        fprintf(stderr,"\nCOST31 %u %u %llu %.12f\n",prefix,peak,scales,bits);
        exit(0);
    }
}
