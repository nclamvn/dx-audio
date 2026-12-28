#pragma once
#include "fmt.hpp"
#include <omp.h>
namespace dx63 {
using namespace std;
inline __m512bh vec(const U*x){return (__m512bh)_mm512_loadu_si512(x);}
struct alignas(64) Workspace {B a[TILE],b[TILE];Tmp buf;};
inline const B* climb(const Tile&t,Workspace&w){
 const B* src=t.end-t.count;
 // The last few bytes of a level share a load with the next level.
 // Discard those high bits before expandload. Every record stream has a guard.
 #pragma GCC unroll 2
 for(int j=9;j>=0;j--){
  const int n=u16(t.meta+64+j*2);
  B*dst=(j&1)?w.b:w.a;
  const B*bits=t.tail;
  for(int k=0;k<j;k++)bits+=(u16(t.meta+64+2*k)+7)/8;
  __m512i fill=_mm512_set1_epi8(3+j);
  int i=0;
  for(;i+256<=n;i+=256,bits+=32){
   W m0=d54::word(bits),m1=d54::word(bits+8),m2=d54::word(bits+16),m3=d54::word(bits+24);
   int a=__builtin_popcountll(m0),b=__builtin_popcountll(m1),c=__builtin_popcountll(m2),d=__builtin_popcountll(m3);
   auto x0=_mm512_mask_expandloadu_epi8(fill,m0,src);
   auto x1=_mm512_mask_expandloadu_epi8(fill,m1,src+a);
   auto x2=_mm512_mask_expandloadu_epi8(fill,m2,src+a+b);
   auto x3=_mm512_mask_expandloadu_epi8(fill,m3,src+a+b+c);
   _mm512_store_si512(dst+i,x0);_mm512_store_si512(dst+i+64,x1);
   _mm512_store_si512(dst+i+128,x2);_mm512_store_si512(dst+i+192,x3);
   src+=(a+b)+(c+d);
  }
  for(;i<n;i+=64,bits+=8){
   W mask=_bzhi_u64(d54::word(bits),min(64,n-i));
   _mm512_store_si512(dst+i,_mm512_mask_expandloadu_epi8(fill,mask,src));
   src+=__builtin_popcountll(mask);
  }
  src=dst;
 }
 return src;
}
template<int pf,bool col,bool wide,bool validate=false,bool unpack=false>
__attribute__((noinline)) void fused(const Tile&t,const int16_t* __restrict delta,Workspace&w,const U* __restrict x,float* __restrict y,const U*ref){
 const int width=t.width;
 const B* root=t.root;
 for(const B*q=t.tail;q<t.end;q+=128)__builtin_prefetch(q,0,3);
 for(int i=0;i<pf*320;i+=128)__builtin_prefetch(root+i,0,3);
 auto src=climb(t,w);
 auto lut=_mm512_loadu_si512(t.meta);
 auto ms=_mm512_set1_epi8(48);
 for(int row=0;row<t.rows;row++){
  auto shift=_mm512_set1_epi16(8*int8_t(t.row[row]));
  __m512 a={},b={};
  for(int u=0;u<width;u+=256,root+=320){
   if constexpr(pf>0){
    const B*q=(const B*)(uintptr_t(root)+pf*320);
    __builtin_prefetch(q,0,3);__builtin_prefetch(q+64,0,3);__builtin_prefetch(q+128,0,3);__builtin_prefetch(q+192,0,3);__builtin_prefetch(q+256,0,3);
   }
   W l[4],r[4],m[4];int pop[4];
   #pragma GCC unroll 4
   for(int k=0;k<4;k++){
    l[k]=d54::word(root+16*k);r[k]=d54::word(root+16*k+8);
    m[k]=l[k]&r[k];pop[k]=__builtin_popcountll(m[k]);
   }
   const B* res[4]={src,src+pop[0],src+pop[0]+pop[1],src+pop[0]+pop[1]+pop[2]};
   src+=(pop[0]+pop[1])+(pop[2]+pop[3]);
   #pragma GCC unroll 4
   for(int k=0;k<4;k++){
    auto sm=_mm512_load_si512(root+64+64*k);
    auto v=_mm512_maskz_set1_epi8(l[k],1);
    v=_mm512_mask_set1_epi8(v,r[k],2);
    v=_mm512_mask_expandloadu_epi8(v,m[k],res[k]);
    auto code=_mm512_xor_si512(v,_mm512_and_si512(ms,_mm512_srli_epi16(sm,2)));
    auto e=_mm512_permutexvar_epi8(code,lut);
    if constexpr(wide)e=_mm512_mask_mov_epi8(e,_mm512_cmpge_epu8_mask(v,_mm512_set1_epi8(64)),v);
    int off=u+64*k;
    auto s=shift,h=shift;
    if constexpr(col){s=_mm512_add_epi16(s,_mm512_loadu_si512(delta+off));h=_mm512_add_epi16(h,_mm512_loadu_si512(delta+off+32));}
    auto lo=_mm512_unpacklo_epi8(sm,e),hi=_mm512_unpackhi_epi8(sm,e);
    lo=_mm512_add_epi16(s,_mm512_shrdi_epi16(lo,lo,1));
    hi=_mm512_add_epi16(h,_mm512_shrdi_epi16(hi,hi,1));
    if constexpr(validate){
     auto q=ref+row*width+off;
     check(!_mm512_cmpneq_epi16_mask(lo,_mm512_loadu_si512(q)));
     check(!_mm512_cmpneq_epi16_mask(hi,_mm512_loadu_si512(q+32)));
    }
    if constexpr(unpack){
     auto q=w.buf.w+row*width+off;_mm512_storeu_si512(q,lo);_mm512_storeu_si512(q+32,hi);
    }else{
     a=_mm512_dpbf16_ps(a,(__m512bh)lo,vec(x+off));
     b=_mm512_dpbf16_ps(b,(__m512bh)hi,vec(x+off+32));
    }
   }
  }
  if constexpr(!unpack)y[row]=float(double(_mm512_reduce_add_ps(a))+double(_mm512_reduce_add_ps(b)));
 }
}
template<bool verify=false,bool copy=false> inline void execute(int id,const Tile&t,const int16_t*d,Workspace&w,const U*x,float*y,const U*ref=nullptr){
 #define MODE(P,C,W) fused<P,C,W,verify,copy>(t,d,w,x,y,ref)
 #define TRY(P) if(t.kind==6)MODE(P,true,false);else MODE(P,false,false);return
 if(t.kind==7){MODE(4,true,true);return;}
 if(t.kind==5){MODE(4,false,true);return;}
 if constexpr(copy){TRY(4);}
 switch(id){case 0:{TRY(0);} case 1:{TRY(2);}case 2:{TRY(6);}case 3:{TRY(14);}default:abort();}
 #undef MODE
 #undef TRY
}
inline void raw(const U*w,const U*x,float*y,int n,int rows){
 for(int r=0;r<rows;r++,w+=n){
  __m512 a={},b={};
  for(int i=0;i<n;i+=64){
   a=_mm512_dpbf16_ps(a,vec(w+i),vec(x+i));b=_mm512_dpbf16_ps(b,vec(w+i+32),vec(x+i+32));
  }
  y[r]=float(double(_mm512_reduce_add_ps(a))+double(_mm512_reduce_add_ps(b)));
 }
}
}
