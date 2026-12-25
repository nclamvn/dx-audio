// Count actual V3.3 arithmetic calls and aggregate escapes at logical boundaries.
#pragma once
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <initializer_list>
#include <cstdint>
namespace tap36 {
struct Word {
    double bits;
    uint16_t id,y,n,ch,v[8];
};
static_assert(sizeof(Word)==32);
struct Bin {long long count=0,steps=0;double cost=0;};
struct Tap {
    FILE* out=nullptr;
    Bin stat[33]{};
    long long steps=0,part=0;
    unsigned long long scales=0;
    unsigned peak=0;
    double bits=0,acc=0;
    Tap(){
        const char* name=getenv("DX36_OUT");
        if(!name || !(out=fopen(name,"wbx")))exit(121);
    }
    void read(unsigned scale,unsigned freq){
        if(!freq||freq>scale)abort();
        double x=std::log2(double(scale)/freq);
        ++steps;++part;bits+=x;acc+=x;scales+=scale;
        if(scale>peak)peak=scale;
    }
    void close(int id){
        if(!part)abort();
        ++stat[id].count;
        stat[id].steps+=part;
        stat[id].cost+=acc;
        acc=0;part=0;
    }
    int emit(int y,int id,int n,int ch=0,int a=0,int b=0,int c=0,int d=0,
             int e=0,int f=0,int g=0,int h=0){
        if(id<=0||id>=33||y<0||y>=n||n>289||ch<0||ch>15){
            fprintf(stderr,"invalid %d %d %d %d\n",id,y,n,ch);abort();
        }
        Word w{acc,uint16_t(id),uint16_t(y),uint16_t(n),uint16_t(ch),{}};
        int j=0;
        for(int v:{a,b,c,d,e,f,g,h}){
            if(v<0||v>65535){fprintf(stderr,"feature %d %d %d\n",id,j,v);abort();}
            w.v[j++]=uint16_t(v);
        }
        if(fwrite(&w,sizeof(w),1,out)!=1)abort();
        close(id);return y;
    }
    ~Tap(){
        if(part||fclose(out))abort();
        fprintf(stderr,"\nALL36 %lld %.12f %u %llu\n",steps,bits,peak,scales);
        for(int i=0;i<33;i++)
            fprintf(stderr,"ROW36 %d %lld %lld %.12f\n",i,stat[i].count,stat[i].steps,stat[i].cost);
    }
};
inline Tap t;
}
