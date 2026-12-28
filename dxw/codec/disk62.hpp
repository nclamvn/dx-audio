// Compact restart layout. Split off the headers, keep roots verbatim,
// remove only the zero suffix of each 64-bit-aligned exception lane.
#pragma once
#include "predict.hpp"
#include <zstd.h>
namespace disk62 {
using namespace std;
inline int u32(const B* p){int a;memcpy(&a,p,4);return a;}
inline unsigned u16(const B* p){uint16_t a;memcpy(&a,p,2);return a;}
template<bool encode> void visit(int r,int c,const B*input,size_t len,B*dest,size_t outlen,V&head,V&payload){
 size_t a=0,h=0,w=0;
 auto header=[&](size_t n){
   const B*p;
   if constexpr(encode){check(n<=len-a);p=input+a;head.insert(head.end(),p,p+n);a+=n;}
   else{check(n<=head.size()-h && n<=outlen-w);p=head.data()+h;memcpy(dest+w,p,n);h+=n;w+=n;}
   return p;
 };
 auto data=[&](size_t n,size_t pad=0){
   if constexpr(encode){
     check(n+pad<=len-a);payload.insert(payload.end(),input+a,input+a+n);a+=n;
     while(pad--)check(input[a++]==0);
   }else{
     check(n<=len-a&&n+pad<=outlen-w);
     memcpy(dest+w,input+a,n);a+=n;w+=n;
     if(pad){memset(dest+w,0,pad);w+=pad;}
   }
 };
 check(c>=64&&c<=65536&&c%64==0&&r>=1&&r<=200000);
 B col=*header(1);check(col<=1);if(col)header(2*c);
 for(int i=0;i<r;){
   auto p=header(9);int rows=u32(p),n=u32(p+4),tag=p[8];check(rows==min(65536/c,r-i));i+=rows;
   check(n>0&&n<=2*rows*c);
   if(!tag){check(n==2*rows*c);data(n);continue;}
   check(tag>=4&&tag<=7&&bool(col)==(tag>=6));
   auto q=header(rows+84)+rows+64;int main=rows*c*5/4;
   data(main);n-=main+rows+84;
   for(int j=0;j<10;j++){
    int l=u16(q+j*2),padded=(l+63)/64*8,kept=(l+7)/8;
    data(kept,padded-kept);n-=padded;
   }
   check(n>=0&&n<=65536);data(n);
 }
 check(a==len);
 if constexpr(!encode)check(w==outlen&&h==head.size());
}
inline void decode(const B*p,size_t n,int r,int c,B*out,size_t len){
 check(n>=8);int h=u32(p),z=u32(p+4);
 check(h>0&&h<=64<<20&&z>0&&size_t(z)<=n-8);
 V head(h),unused;
 check(ZSTD_decompress(head.data(),h,p+8,z)==size_t(h));
 visit<false>(r,c,p+8+z,n-8-z,out,len,head,unused);
}
}
