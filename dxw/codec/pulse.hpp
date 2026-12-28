#pragma once
#include "codec.hpp"
#include <algorithm>
#include <array>
#include <utility>
// DX V5.4 research reader for trusted, prevalidated blocks. Little endian x86_64.
// Source index that makes unpacklo/unpackhi emit weights in the original order.
namespace d54 {
using namespace std;
constexpr int H=13;
constexpr int HEAD=64+(H-3)*2;
inline W word(const B*p){W x;memcpy(&x,p,8);return x;}
inline int trans(int j){return (j&48)/2+(j&7)+((j&8)<<2);}
inline int inv(int j){return (j&24)*2+(j&7)+((j&32)>>2);}
inline int context(U w,int bits){return ((w&127)>>(7-bits))<<(6-bits);}
struct Code {
  B rank[4][256]{},lut[64]{};
  bool init(const U*a,int n,int bits,bool wide){
    int count[4][256]={};
    for(int i=0;i<n;i++)++count[context(a[i],bits)>>4][B(a[i]>>7)];
    bool in[256]={},taken[64]={};int slot[256];fill_n(slot,256,-1);
    for(int k=0;k<4;k++){
        int id[256];iota(id,id+256,0);
        auto f=count[k];
        for(int j=0;j<256;j++)in[j]|=f[j]!=0;
        partial_sort(id,id+H,id+256,[&](int i,int j){return f[i]!=f[j]?f[i]>f[j]:i<j;});
        fill_n(rank[k],256,255);
        for(int j=0;j<H&&f[id[j]];j++){
            int pos=16*k+j;taken[pos]=true;lut[pos]=id[j];slot[id[j]]=pos;rank[k][id[j]]=j;
        }
    }
    int free=0;
    for(int j=0;j<256;j++)if(in[j]&&slot[j]<0&&(!wide||j<64)){
        while(free<64&&taken[free])++free;
        if(free>=64)return false;
        lut[free]=j;slot[j]=free;taken[free++]=true;
    }
    for(int k=0;k<4;k++)for(int j=0;j<256;j++)if(count[k][j]&&rank[k][j]==255){
        int value=wide&&j>=64?j:(slot[j]^(k*16));
        if(value<H)return false;
        rank[k][j]=value;
    }
    return true;
  }
};
// The last literal is a lookup index XOR context. The decoder does not need
// the mantissa at intermediate levels, only at the final gather.
inline V pack(const U*a,int n,int bits=2,bool wide=false){
  check(n>0 && n<=TILE && n%64==0);
  Code c;if(!c.init(a,n,bits,wide))return {};
  V out(HEAD+n+n/4);memcpy(out.data(),c.lut,64);
  B* root=out.data()+HEAD;alignas(64) B next[TILE]{};
  int z=0;
  for(int i=0;i<n;i+=64){
    alignas(64) B rg[64];
    for(int j=0;j<64;j++){
        U u=a[i+trans(j)];int e=B(u>>7);
        rg[j]=c.rank[context(u,bits)>>4][e];root[16+j]=B((u<<1)|(u>>15));
    }
    auto v=_mm512_load_si512(rg);auto m=_mm512_cmpge_epu8_mask(v,_mm512_set1_epi8(3));
    W x=m|_mm512_cmpeq_epi8_mask(v,_mm512_set1_epi8(1));
    W y=m|_mm512_cmpeq_epi8_mask(v,_mm512_set1_epi8(2));
    memcpy(root,&x,8);memcpy(root+8,&y,8);root+=80;
    _mm512_mask_compressstoreu_epi8(next+z,m,v);z+=__builtin_popcountll(m);
  }
  for(int k=3;k<H;k++){
    if(z>=65536)return {};
    U cnt=z;memcpy(out.data()+64+2*(k-3),&cnt,2);
    size_t pos=out.size();out.resize(pos+8*((z+63)/64));int w=0;
    for(int j=0;j<z;j+=64){
        auto v=_mm512_load_si512(next+j);
        W mask=_mm512_cmpneq_epi8_mask(v,_mm512_set1_epi8(k));
        if(z-j<64)mask&=(W(1)<<(z-j))-1;
        memcpy(out.data()+pos+j/8,&mask,8);
        _mm512_mask_compressstoreu_epi8(next+w,mask,v);w+=__builtin_popcountll(mask);
    }
    z=w;
  }
  out.insert(out.end(),next,next+z);
  return out;
}
inline void merge(__m512i e,__m512i sm,U* p){
    auto x=_mm512_unpacklo_epi8(sm,e),y=_mm512_unpackhi_epi8(sm,e);
    _mm512_storeu_si512(p,_mm512_shrdi_epi16(x,x,1));
    _mm512_storeu_si512(p+32,_mm512_shrdi_epi16(y,y,1));
}
inline void up(const B *p,int cnt,const B* src,B* dst,int k){
    auto value=_mm512_set1_epi8(k);
    int i=0;
    for(;i+128<=cnt;i+=128,p+=16){
        W a=word(p),b=word(p+8);
        auto x=_mm512_mask_expandloadu_epi8(value,a,src);
        auto y=_mm512_mask_expandloadu_epi8(value,b,src+__builtin_popcountll(a));
        _mm512_storeu_si512(dst+i,x);_mm512_storeu_si512(dst+i+64,y);
        src+=__builtin_popcountll(a)+__builtin_popcountll(b);
    }
    for(;i<cnt;i+=64,p+=8){
        W a=word(p);
        _mm512_storeu_si512(dst+i,_mm512_mask_expandloadu_epi8(value,a,src));
        src+=__builtin_popcountll(a);
    }
}
template<int bits,bool shifts=false,bool cols=false,bool wide=false>
inline void unpack(const B* p,int n,Tmp&t,int width=0,const int16_t*delta=nullptr){
    const B*rs=p;
    if constexpr(!shifts)width=n;
    else p+=n/width;
    int cnt[H];const B* start[H];
    auto lut=_mm512_loadu_si512(p);
    const B* root=p+HEAD;const B* src=root+n+n/4;
    for(int k=3;k<H;k++){
        U len;memcpy(&len,p+64+2*(k-3),2);cnt[k]=len;start[k]=src;src+=((len+63)>>6)*8;
    }
    for(int k=H-1;k>=3;k--){
        auto dst=k%2?t.e:(B*)t.w;
        up(start[k],cnt[k],src,dst,k);src=dst;
    }
    const auto mask=_mm512_set1_epi8(bits==2?48:bits==1?32:0);
    for(int row=0;row<n;row+=width){
      auto adj=_mm512_setzero_si512();
      if constexpr(shifts)adj=_mm512_set1_epi16(8*int8_t(*rs++));
      for(int u=0;u<width;u+=64,root+=80){
        W a=word(root),b=word(root+8),m=a&b;
        auto sm=_mm512_loadu_si512(root+16);
        auto r=_mm512_maskz_set1_epi8(a,1);
        r=_mm512_mask_set1_epi8(r,b,2);
        r=_mm512_mask_expandloadu_epi8(r,m,src);src+=__builtin_popcountll(m);
        auto code=_mm512_xor_si512(r,_mm512_and_si512(mask,_mm512_srli_epi16(sm,2)));
        auto e=_mm512_permutexvar_epi8(code,lut);
        if constexpr(wide)e=_mm512_mask_mov_epi8(e,_mm512_cmpge_epu8_mask(r,_mm512_set1_epi8(64)),r);
        if constexpr(!shifts)merge(e,sm,t.w+row+u);
        else {
          auto x=_mm512_unpacklo_epi8(sm,e),y=_mm512_unpackhi_epi8(sm,e);
          auto lo=adj,hi=adj;
          if constexpr(cols){
             lo=_mm512_add_epi16(lo,_mm512_loadu_si512(delta+u));
             hi=_mm512_add_epi16(hi,_mm512_loadu_si512(delta+u+32));
          }
          _mm512_storeu_si512(t.w+row+u,_mm512_add_epi16(lo,_mm512_shrdi_epi16(x,x,1)));
          _mm512_storeu_si512(t.w+row+u+32,_mm512_add_epi16(hi,_mm512_shrdi_epi16(y,y,1)));
        }
      }
    }
}
// Equivalent optimized layout control for F3, using the original F3 bytes
// after invertible order and sign/fraction permutation at pack time.
inline V fplus(const U*a,int n){
    alignas(64) U order[TILE];
    for(int i=0;i<n;i+=64)for(int j=0;j<64;j++)order[i+j]=a[i+trans(j)];
    V b=f3pack(order,n);B*p=b.data()+8;
    for(int i=0;i<n;i+=64){
        W m=word(p)&word(p+8)&word(p+16);p+=24;
        for(int j=0;j<64;j++)p[j]=B((p[j]<<1)|(p[j]>>7));
        p+=64+__builtin_popcountll(m);
    }
    return b;
}
inline void readplus(const B*p,int n,Tmp&t){
    auto lut=_mm512_set1_epi64(word(p));p+=8;
    #pragma GCC unroll 4
    for(int i=0;i<n;i+=64){
        W a=word(p),b=word(p+8),c=word(p+16),m=a&b&c;
        auto sm=_mm512_loadu_si512(p+24);
        auto q=_mm512_maskz_set1_epi8(a,1);
        q=_mm512_or_si512(q,_mm512_maskz_set1_epi8(b,2));
        q=_mm512_or_si512(q,_mm512_maskz_set1_epi8(c,4));
        auto e=_mm512_mask_expandloadu_epi8(_mm512_shuffle_epi8(lut,q),m,p+88);
        p+=88+__builtin_popcountll(m);merge(e,sm,t.w+i);
    }
}
} // namespace
