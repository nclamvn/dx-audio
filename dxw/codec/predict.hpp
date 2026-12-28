#pragma once
#include "source.hpp"
#include "pulse.hpp"
namespace d54 {
using namespace std;
using Col=vector<int16_t>;
struct Sense {
 map<string,Col> cols;
 map<string,double> spread;
 // Whole-column scale is estimated before the serving copy is built.
 void train(string k){
    vector<int64_t>s;int nrow=0;
    source(k,[&](string name,int rows,int c,int j,int nb,U*p,int n,const B*z,int m){
        if(rows==1)return;
        if(!j){s.assign(c,0);nrow=0;}
        for(int i=0;i<n;i+=c)for(int u=0;u<c;u++)s[u]+=p[i+u]&32767;
        nrow+=n/c;
        if(j==nb-1){
          check(nrow==rows);
          auto &g=cols[name];g.resize(c);double mean=double(accumulate(s.begin(),s.end(),int64_t(0)))/rows/c;
          double var=0;
          for(int u=0;u<c;u++){
            double diff=double(s[u])/rows-mean;int v=round(diff/8.0);
            g[u]=max(-128,min(v,127))*8;var+=diff*diff;
          }
          spread[name]=sqrt(var/c)/128;
        }
    });
 }
};
inline V adjust(const U*p,int n,int c,const int16_t*g,U*a){
 V offsets(n/c);
 for(int i=0;i<n;i+=c){
     int sum=0;for(int u=0;u<c;u++)sum+=(p[i+u]&32767);
     int d=(sum+4*c)/(c*8)-120*16-1;
     d=max(-128,min(127,d));offsets[i/c]=B(d);
     if(g)for(int u=0;u<c;u++)a[i+u]=p[i+u]-8*d-g[u];
     else for(int u=0;u<c;u++)a[i+u]=p[i+u]-8*d;
 }
 return offsets;
}
}
namespace d54 {
// Public mode tags: 0 raw, 1 DX53, 2 F3, 3 F3+, 4..7 DX54 variants
// 4/5 row-only with narrow/wide dictionary; 6/7 row and column.
inline bool usecol(double spread,int rows){return spread>0.10&&rows>=256;}
inline V prepare(const U*p,int n,int c,const int16_t*d,int &mode){
 alignas(64) U a[TILE];auto shifts=adjust(p,n,c,d,a);mode=d?6:4;
 auto b=d54::pack(a,n,2);
 if(b.empty()){b=d54::pack(a,n,2,true);mode++;}
 if(b.empty()||b.size()+shifts.size()>=2u*n){mode=0;return V((const B*)p,(const B*)(p+n));}
 b.insert(b.begin(),shifts.begin(),shifts.end());
 return b;
}
inline const U* restore(const B*p,int len,int mode,int n,int c,Tmp&t,const int16_t*d){
 switch(mode){
 case 0:return (const U*)p;
 case 1:dxread(p,len,n,t);break;
 case 2:f3read(p,p+len,n,t.w);break;
 case 3:readplus(p,n,t);break;
 case 4:unpack<2,true,false,false>(p,n,t,c);break;
 case 5:unpack<2,true,false,true>(p,n,t,c);break;
 case 6:unpack<2,true,true,false>(p,n,t,c,d);break;
 case 7:unpack<2,true,true,true>(p,n,t,c,d);break;
 default:check(false);
 }
 return t.w;
}
inline const U* get(const Block&b,Tmp&t,int c,const Col&d){
 return restore(b.data.get(),b.len,b.kind,b.rows*c,c,t,d.data());
}
// One-time bounds check for DX54 before use of the hot inner loop.
inline void validate(const B*p,int bytes,int n,int width){
 check(n>0&&n<=TILE&&width>0&&!(width%64)&&!(n%width));
 Reader rd{p,p+bytes};rd.take(n/width);
 auto head=rd.take(HEAD);
 int cnt=0;
 for(int i=0;i<n;i+=64){auto b=rd.take(80);cnt+=__builtin_popcountll(word(b)&word(b+8));}
 for(int k=3;k<H;k++){
   U len;memcpy(&len,head+64+2*(k-3),2);check(len==cnt);cnt=0;
   for(int j=0;j<len;j+=64){
      W mask=word(rd.take(8));if(len-j<64)check(!(mask>>(len-j)));cnt+=__builtin_popcountll(mask);
   }
 }
 rd.take(cnt);check(rd.p==rd.end);
}
}
