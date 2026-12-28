#include "kernel.hpp"
#include <unistd.h>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
using namespace dx63;
int main(int argc,char**argv){
 check(argc==3);ifstream idx(argv[1]);int fd=open(argv[2],O_RDONLY);
 struct stat st;check(fd>=0&&!fstat(fd,&st));auto base=(const B*)mmap(nullptr,st.st_size,PROT_READ,MAP_PRIVATE,fd,0);check(base!=MAP_FAILED);
 size_t at,n,old;string gg,k,pack,sha;int r,c,mat=0;vector<U>x(TILE);
 for(int i=0;i<TILE;i++)x[i]=U(0x3c00+((i*937)&1023)+(i%3==2?32768:0));
 while(idx>>gg>>k>>r>>c>>at>>n>>old>>pack>>sha){
  check(at+n+16<=size_t(st.st_size)&&digest(base+at,n)==pack);
  Tensor m;m.parse(base+at,n,r,c);vector<U> all(size_t(r)*c);
  #pragma omp parallel
  {
   Workspace w;Tmp tmp{};float ref[256],y[256];
   #pragma omp for schedule(dynamic,2)
   for(int i=0;i<int(m.tiles.size());i++){
    auto&t=m.tiles[i];auto d=m.col.data();
    auto a=expand(t,d,tmp);size_t bytes=size_t(t.rows)*c*2;
    raw(a,x.data(),ref,c,t.rows);
    execute<false,true>(2,t,d,w,nullptr,nullptr);
    check(!memcmp(a,w.buf.w,bytes));memcpy(all.data()+size_t(t.first)*c,w.buf.w,bytes);
    for(int plan=0;plan<4;plan++){
     execute<true>(plan,t,d,w,x.data(),y,a);check(!memcmp(ref,y,t.rows*4));
     execute(plan,t,d,w,x.data(),y);check(!memcmp(ref,y,t.rows*4));
    }
   }
  }
  check(sha==digest(all.data(),all.size()*2));
  cout.write((char*)all.data(),all.size()*2);check(bool(cout));
  cerr<<k<<" "<<all.size()<<" "<<m.tiles.size()<<" "<<sha<<endl;mat++;
 }
 check(idx.eof()&&mat==253);
}
