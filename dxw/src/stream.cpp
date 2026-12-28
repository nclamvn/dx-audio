// Low-memory auditor. Hash the shard while streaming. Output only counters and digests.
#include "repack.inc"
#include "kernel.hpp"
struct Sha {
 SHA256_CTX ctx;
 Sha(){SHA256_Init(&ctx);}
 void add(const void*p,size_t n){check(SHA256_Update(&ctx,p,n));}
 string finish(){unsigned char v[32];SHA256_Final(v,&ctx);ostringstream o;
 for(auto x:v)o<<hex<<setw(2)<<setfill('0')<<int(x);
 return o.str();}
};
int main(int argc,char**argv){
 ios::sync_with_stdio(false);cin.tie(nullptr);
 check(argc==4);ifstream idx(argv[1]);string wanted=argv[2];size_t size=stoull(argv[3]),consumed=0;
 Sha source,restored;
 auto read=[&](void*p,size_t n){cin.read((char*)p,n);check(bool(cin));source.add(p,n);consumed+=n;};
 size_t hs;read(&hs,8);check(hs<16ull<<20);V header(hs);
 read(header.data(),hs);restored.add(&hs,8);restored.add(header.data(),hs);
 string key,sha,ref;int r,c;size_t basebytes,plain;
 while(idx>>key>>r>>c>>sha>>ref>>basebytes>>plain){
  check(r>=1&&r<250000&&c>=64&&c<=TILE);
  size_t n=size_t(r)*c;vector<U>w(n);read(w.data(),2*n);check(digest(w.data(),2*n)==sha);
  if(r==1){
   restored.add(w.data(),n*2);
   cout<<key<<" "<<n<<" vector "<<n*2<<" "<<sha<<" "<<sha<<" 0"<<endl;
   continue;
  }
  check(c%256==0);
  vector<int64_t>sums(c);vector<int16_t> col(c);
  for(int i=0;i<r;i++)for(int j=0;j<c;j++)sums[j]+=w[size_t(i)*c+j]&32767;
  double mean=double(accumulate(sums.begin(),sums.end(),int64_t(0)))/r/c,var=0;
  for(int j=0;j<c;j++){
   double delta=double(sums[j])/r-mean;var+=delta*delta;
   col[j]=8*clamp(int(round(delta/8.0)),-128,127);
  }
  bool use=d54::usecol(sqrt(var/c)/128,r);int step=TILE/c,nb=(r+step-1)/step;
  vector<V> tmp(nb);vector<int>mode(nb);
  #pragma omp parallel for schedule(dynamic,2)
  for(int z=0;z<nb;z++){
   int nr=min(step,r-step*z);
   tmp[z]=d54::prepare(w.data()+size_t(step)*c*z,nr*c,c,use?col.data():nullptr,mode[z]);
  }
  V b; b.reserve(basebytes);b.push_back(use);
  auto append=[&](const void*p,size_t n){b.insert(b.end(),(const B*)p,(const B*)p+n);};
  if(use)append(col.data(),2*c);
  size_t literal=0;
  for(int z=0;z<nb;z++){
   int nr=min(step,r-step*z),len=tmp[z].size();
   append(&nr,4);append(&len,4);b.push_back(B(mode[z]));append(tmp[z].data(),len);
   if(mode[z]==0)literal+=nr*c;
   V().swap(tmp[z]);
  }
  check(literal==plain&&b.size()==basebytes&&digest(b.data(),b.size())==ref);
  string kind="dx63";size_t bytes;string packed;
  if(literal){
   // Standalone fallback for tensors containing raw tiles. No fused inference claim.
   kind="r54";const B*p=b.data()+1+(use?2*c:0);Tmp temp;
   for(int z=0;z<nb;z++){
    int rows=u32(p),l=u32(p+4),tag=p[8];p+=9;
    auto u=d54::restore(p,l,tag,rows*c,c,temp,use?col.data():nullptr);
    check(!memcmp(w.data()+size_t(step)*c*z,u,size_t(rows)*c*2));
    restored.add(u,size_t(rows)*c*2);p+=l;
   }
   check(p==b.data()+b.size());bytes=b.size();packed=ref;
  }else{
   auto o=repack(b,r,c);V().swap(b);bytes=o.size();packed=digest(o.data(),bytes);
   void*ptr;check(!posix_memalign(&ptr,64,bytes+64));memcpy(ptr,o.data(),bytes);memset((B*)ptr+bytes,0,64);V().swap(o);
   Tensor t;t.parse((const B*)ptr,bytes,r,c);
   #pragma omp parallel
   {
    Workspace work;
    #pragma omp for schedule(dynamic,2)
    for(int i=0;i<int(t.tiles.size());i++){
     auto&z=t.tiles[i];execute<false,true>(2,z,t.col.data(),work,nullptr,nullptr);
     U*u=w.data()+size_t(z.first)*c;
     check(!memcmp(u,work.buf.w,2*z.rows*c));memcpy(u,work.buf.w,2*z.rows*c);
    }
   }
   restored.add(w.data(),2*n);free(ptr);
  }
  cout<<key<<" "<<n<<" "<<kind<<" "<<bytes<<" "<<sha<<" "<<packed<<" "<<literal<<endl;
 }
 check(idx.eof()&&cin.peek()==EOF&&consumed==size);
 auto in=source.finish(),out=restored.finish();check(in==wanted&&in==out);
 cerr<<"SHA256 "<<in<<" "<<out<<" "<<size<<endl;
 return 0;
}
