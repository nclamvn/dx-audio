#include "kernel.hpp"
#include "ggml-cpu-impl.h"
#include <random>
#include <unordered_map>
using namespace dx63;
#include "panel.hpp"
extern "C" {int dx_mode=0;}
struct Plan:Tensor{
 int bin=0,pick=0;
 double escapes=0;
 void init(){
  size_t counts=0;
  for(auto&t:tiles)counts+=u16(t.meta+64);
  escapes=double(counts)/r/c;
  bin=int(c>=8192)*4+int(!col.empty())*2+int(escapes>=0.25);
 }
};
static map<string,Plan> model;
static unique_ptr<Workspace[]> workers;
static int threads;
static long muls=0,lookups=0;
long dx_muls(){return muls;}
long dx_lookups(){return lookups;}
void begin_dx(int nt,int width,int f){
 dx_mode=1;threads=nt;workers.reset(new Workspace[nt]{});
}
void attach_dx(string name,int r,int c,bool,const B*ptr,size_t n){
 check(!model.count(name));auto&m=model[name];m.parse(ptr,n,r,c);m.init();
}
void pick_dx(){
 vector<U> x(TILE);
 for(size_t i=0;i<x.size();i++)x[i]=U(0x3c00+((i*937)&1023)+(i%3==2?32768:0));
 auto env=getenv("DX63_PLAN");string policy=env?env:"auto";
 mt19937 rng(6301);double start=omp_get_wtime();
 for(int g=0;g<8;g++){
  struct Item{const Tile*t;const int16_t*d;};
  vector<Item> s;
  for(auto&[k,m]:model)if(g==m.bin)for(auto&z:m.tiles)s.push_back({&z,m.col.data()});
  if(s.empty())continue;
  shuffle(s.begin(),s.end(),rng);s.resize(min(size_t(384),s.size()));
  int win=2;
  if(policy!="auto"){win=stoi(policy);check(win>=0&&win<=3);}
  else if(s.size()>=48){
   vector<float> v(s.size()*256),ref;array<vector<double>,4> perf;
   auto measure=[&](int id){
    double t=omp_get_wtime();
    #pragma omp parallel for schedule(static) num_threads(threads)
    for(int i=0;i<int(s.size());i++){
     auto&u=s[i];execute(id,*u.t,u.d,workers[omp_get_thread_num()],x.data(),v.data()+size_t(i)*256);
    }
    double dt=omp_get_wtime()-t;
    if(ref.empty())ref=v;else check(!memcmp(ref.data(),v.data(),v.size()*4));return dt;
   };
   measure(2);array<int,4> seq{0,1,2,3};
   for(int round=0;round<5;round++){
    shuffle(seq.begin(),seq.end(),rng);
    for(int k:seq)perf[k].push_back(measure(k));
   }
   cerr<<"TUNE "<<g<<" "<<s.size();
   for(int j=0;j<4;j++){
    sort(perf[j].begin(),perf[j].end());cerr<<" "<<perf[j][2];
   }
   for(int j=0;j<4;j++)if(perf[j][2]<.985*perf[win][2])win=j;
   cerr<<" "<<win<<endl;
  }
  for(auto&[name,m]:model)if(m.bin==g)m.pick=win;
 }
 cerr<<"CAL_SECONDS "<<omp_get_wtime()-start<<endl;
 for(auto&[name,m]:model)cerr<<"CHOOSE "<<name<<" "<<m.bin<<" "<<m.pick<<" "<<m.escapes<<'\n';
}
void verify_dx(string name){}
extern "C" void dx_multiply(const ggml_compute_params*p,ggml_tensor*d,const void*act){
 auto a=d->src[0],b=d->src[1];int ith=p->ith;if(!ith)muls++;
 int n=a->ne[0],r=a->ne[1],nt=b->ne[1];
 check(n%256==0&&n<=TILE&&r>1&&a->ne[2]==1&&a->ne[3]==1&&b->ne[2]==1&&b->ne[3]==1&&d->nb[1]==4ull*r&&d->type==GGML_TYPE_F32&&ith<threads);
 const U*x=(const U*)act;float*out=(float*)d->data;
 const Plan*m=dx_mode==1?&model.at(a->name):nullptr;
 int step=TILE/n,nb=(r+step-1)/step;
 if(m)check(m->r==r&&m->c==n&&int(m->tiles.size())==nb);
 auto&work=workers[ith];
 for(int j=ith;j<nb;j=ggml_threadpool_chunk_add(p->threadpool,1)){
  int start=j*step,count=min(step,r-start);float*y=out+start;
  const U*w;
  if(m){
   const auto&t=m->tiles[j];
   if(nt==1){execute(m->pick,t,m->col.data(),work,x,y);continue;}
   execute<false,true>(2,t,m->col.data(),work,nullptr,nullptr);w=work.buf.w;
  }else w=(const U*)a->data+size_t(start)*n;
  if(nt==1)raw(w,x,y,n,count);
  else if(n==2048||n==11008)panel::tile<4,5>(w,x,y,n,count,r,nt);
  else if(n>=8000)panel::tile<3,6>(w,x,y,n,count,r,nt);
  else panel::tile<3,8>(w,x,y,n,count,r,nt);
 }
}
extern "C" void dx_rows(const ggml_compute_params*p,ggml_tensor*d){
 auto a=d->src[0],ids=d->src[1];if(!p->ith)lookups++;
 const auto&m=model.at(a->name);auto&work=workers[p->ith];
 check(ggml_is_contiguous(ids)&&ggml_is_contiguous(d)&&ids->type==GGML_TYPE_I32&&d->type==GGML_TYPE_F32&&m.c==a->ne[0]);
 for(int i=p->ith;i<ggml_nelements(ids);i+=p->nth){
  int k=((int32_t*)ids->data)[i];check(k>=0&&k<m.r);
  auto&t=m.tiles.at(k/(TILE/m.c));execute<false,true>(2,t,m.col.data(),work,nullptr,nullptr);
  const U*w=work.buf.w+(k-t.first)*m.c;float*dst=(float*)d->data+size_t(i)*m.c;
  for(int j=0;j<m.c;j++){uint32_t v=uint32_t(w[j])<<16;memcpy(dst+j,&v,4);}
 }
}
