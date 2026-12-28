#pragma once
#include "predict.hpp"
#include <openssl/sha.h>
#include <iomanip>
#include <sstream>
namespace dx63{
using namespace std;
inline string digest(const void*p,size_t n){
 unsigned char v[32];SHA256((const unsigned char*)p,n,v);ostringstream o;
 for(auto x:v)o<<hex<<setw(2)<<setfill('0')<<int(x);
 return o.str();
}
inline int u16(const B*p){U a;memcpy(&a,p,2); return a;}
inline int u32(const B*p){int a;memcpy(&a,p,4);return a;}
inline size_t rootlen(int n){return size_t(n)*5/4;}
struct Tile{
 const B*root,*row,*meta,*tail,*end;
 int first,rows,width,kind,count;
};
struct Tensor{
 int r,c;vector<Tile> tiles;vector<int16_t> col;
 void parse(const B*p,size_t len,int rows,int width){
  r=rows;c=width;check(c>=256&&c<=TILE&&c%256==0&&r>1&&r<=200000);
  auto stop=p+len;size_t fixed=rootlen(size_t(r)*c);check(fixed<len);
  auto root=p;p+=fixed;B flag=*p++;check(flag<=1);
  if(flag){check(stop-p>=2*c);col.resize(c);memcpy(col.data(),p,2*c);p+=2*c;}
  for(int i=0;i<r;){
   int nr=min(TILE/c,r-i);check(stop-p>=nr+3+d54::HEAD);
   int tag=*p++,last=u16(p);p+=2;
   check(tag>=4&&tag<=7&&(tag>=6)==bool(flag));
   auto row=p;p+=nr;auto meta=p;p+=d54::HEAD;
   auto tail=p;int left=nr*c;
   for(int j=0;j<10;j++){int n=u16(meta+64+2*j);check(n<=left);left=n;check(stop-p>=(n+7)/8);p+=(n+7)/8;}
   check(last<=left&&stop-p>=last);p+=last;
   tiles.push_back({root,row,meta,tail,p,i,nr,c,tag,last});root+=rootlen(nr*c);i+=nr;
  }
  check(p==stop);
 }
};
inline void conventional(const Tile&z,B*dst){
 int n=z.rows*z.width;
 memcpy(dst,z.row,z.rows+d54::HEAD);dst+=z.rows+d54::HEAD;
 for(int i=0;i<n/256;i++){
  auto a=z.root+i*320;
  for(int k=0;k<4;k++){
   memcpy(dst,a+16*k,16);memcpy(dst+16,a+64*(1+k),64);dst+=80;
  }
 }
 auto p=z.tail;
 for(int j=0;j<10;j++){
  int n=u16(z.meta+64+2*j);int b=(n+7)/8,pad=((n+63)/64)*8-b;
  memcpy(dst,p,b);p+=b;dst+=b;memset(dst,0,pad);dst+=pad;
 }
 memcpy(dst,p,z.count);check(p+z.count==z.end);
}
inline const U* expand(const Tile&z,const int16_t*d,Tmp&t){
 alignas(64) B scratch[2*TILE+2048];
 conventional(z,scratch);
 return d54::restore(scratch,0,z.kind,z.rows*z.width,z.width,t,d);
}
}
