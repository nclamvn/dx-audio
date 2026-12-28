#include "disk62.hpp"
#include "fmt.hpp"
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>
#include <fcntl.h>
#include <omp.h>
using namespace dx63;
V repack(const V&v,int rows,int c){
 const B *p=v.data();V out(rootlen(size_t(c)*rows));out.reserve(v.size()+128);size_t off=0;
 auto append=[&](int n){check(p+n<=v.data()+v.size());out.insert(out.end(),p,p+n);p+=n;};
 append(*p?1+2*c:1);
 for(int i=0;i<rows;){
  int nr=u32(p),len=u32(p+4),tag=p[8];p+=9;
  check(nr==min(TILE/c,rows-i)&&tag>=4&&tag<=7&&c%256==0);
  const B*stop=p+len;auto meta=p+nr;
  out.push_back(tag);size_t at=out.size();out.resize(at+2);
  append(nr+d54::HEAD);
  for(int j=0;j<nr*c/256;j++){
   B*a=out.data()+off;off+=320;
   for(int k=0;k<4;k++,p+=80){memcpy(a+k*16,p,16);memcpy(a+64*(k+1),p+16,64);}
  }
  for(int j=0;j<10;j++){
   int n=u16(meta+64+2*j);int b=(n+7)/8;
   append(b);for(int z=b;z<((n+63)/64)*8;z++)check(*p++==0);
  }
  int left=stop-p;check(left>=0&&left<65536);out[at]=B(left);out[at+1]=B(left>>8);append(left);i+=nr;
 }
 check(off==rootlen(size_t(c)*rows)&&p==v.data()+v.size());return out;
}
int main(int argc,char**argv){
 check(argc==5);
 ifstream f(argv[1]);int fd=open(argv[2],O_RDONLY);struct stat st;check(fd>=0&&!fstat(fd,&st));size_t fs=st.st_size;
 auto map=(const B*)mmap(nullptr,fs,PROT_READ,MAP_PRIVATE,fd,0);check(map!=MAP_FAILED);
 ofstream g(argv[3],ios::binary);g.exceptions(ios::failbit|ios::badbit);ofstream index(argv[4]);index.exceptions(ios::failbit|ios::badbit);
 string nm,key,hs,raw;int r,c;size_t at,n,bytes;int cnt=0;size_t total=0;
 while(f>>nm>>key>>r>>c>>at>>n>>bytes>>hs>>raw){
  check(at+n<=fs);
  V v(bytes);
  disk62::decode(map+at,n,r,c,v.data(),bytes);
  check(digest(v.data(),bytes)==hs);
  auto z=repack(v,r,c);V().swap(v);
  Tensor t;t.parse(z.data(),z.size(),r,c);vector<U>w(size_t(r)*c);
  #pragma omp parallel
  {
    Tmp temp{};
    #pragma omp for
    for(int i=0;i<int(t.tiles.size());i++){const auto &b=t.tiles[i];auto p=expand(b,t.col.data(),temp);
      memcpy(w.data()+size_t(b.first)*c,p,2*b.rows*c);}
  }
  check(digest(w.data(),w.size()*2)==raw);
  size_t pos=g.tellp(),align=(64-pos%64)%64;B zeros[64]{};g.write((char*)zeros,align);pos+=align;
  index<<nm<<" "<<key<<" "<<r<<" "<<c<<" "<<pos<<" "<<z.size()<<" "<<bytes<<" "<<digest(z.data(),z.size())<<" "<<raw<<endl;
  g.write((char*)z.data(),z.size());cnt++;total+=w.size();
  if(cnt%50==0)cerr<<"verified "<<cnt<<" tensors\n";
 }
 check(f.eof()&&cnt==253&&total==3085697024);
 g.write("DX63END000000000",16);g.close();index.close();munmap((void*)map,fs);close(fd);
}
