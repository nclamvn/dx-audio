// Matched schedule test on real BF16 matrices. Activation vectors are synthetic.
#include "bridge.cpp"
#define main unused_pack
#include "make.cpp"
#undef main
struct Matrix {
 Plan *m;vector<U> weights,x;vector<float> y[3];unique_ptr<B,decltype(&free)> packed{nullptr,free};
};
V pack63(const U*w,int r,int c){
 vector<int64_t>sums(c);vector<int16_t> col(c);
 for(int i=0;i<r;i++)for(int j=0;j<c;j++)sums[j]+=w[size_t(i)*c+j]&32767;
 double mean=double(accumulate(sums.begin(),sums.end(),int64_t(0)))/r/c,var=0;
 for(int j=0;j<c;j++){
  double delta=double(sums[j])/r-mean;var+=delta*delta;
  col[j]=8*clamp(int(round(delta/8.0)),-128,127);
 }
 bool use=d54::usecol(sqrt(var/c)/128,r);
 int step=TILE/c,nb=(r+step-1)/step;
 V img(1+use*2*c);img[0]=use;
 if(use)memcpy(img.data()+1,col.data(),2*c);
 vector<V> tiles(nb);
 #pragma omp parallel for
 for(int i=0;i<nb;i++){
  int nr=min(step,r-i*step),mode;
  V z=d54::prepare(w+size_t(i)*step*c,nr*c,c,use?col.data():nullptr,mode);
  check(mode>=4);auto&v=tiles[i];v.resize(9);int n=z.size();
  memcpy(v.data(),&nr,4);memcpy(v.data()+4,&n,4);v[8]=mode;
  v.insert(v.end(),z.begin(),z.end());
 }
 img.reserve(size_t(2)*r*c);
 for(auto&t:tiles)img.insert(img.end(),t.begin(),t.end());
 return repack(img,r,c);
}
int main(){
 begin_dx(8,0,0);vector<Matrix> ms;ms.reserve(7);
 string file,name,sha;size_t off,total=0,bytes=0;int r,c;
 while(cin>>file>>off>>name>>r>>c>>sha){
  check(c%256==0&&r>0);auto&a=ms.emplace_back();
  ifstream f(file,ios::binary);f.exceptions(ios::failbit|ios::badbit);f.seekg(off);
  size_t n=size_t(r)*c;a.weights.resize(n);a.x.resize(c);for(auto&v:a.y)v.resize(r);
  f.read((char*)a.weights.data(),n*2);check(digest(a.weights.data(),n*2)==sha);
  auto z=pack63(a.weights.data(),r,c);
  void*ptr=nullptr;check(!posix_memalign(&ptr,64,z.size()+64));a.packed.reset((B*)ptr);
  memcpy(ptr,z.data(),z.size());memset((B*)ptr+z.size(),0,64);
  attach_dx(name,r,c,true,(B*)ptr,z.size());a.m=&model.at(name);
  for(auto&t:a.m->tiles){
    execute<false,true>(2,t,a.m->col.data(),workers[0],nullptr,nullptr);
    check(!memcmp(workers[0].buf.w,a.weights.data()+size_t(t.first)*c,t.rows*c*2));
  }
  total+=n;bytes+=z.size();cerr<<"WEIGHTS "<<name<<" "<<n<<" "<<z.size()<<" "<<sha<<endl;
 }
 check(cin.eof()&&ms.size()==7);pick_dx();
 auto input=[&](uint32_t seed){for(auto&a:ms)for(auto&u:a.x){
  seed=1664525u*seed+1013904223u;float v=(int(seed>>8)-8388608)*(1.f/4194304);uint32_t z;memcpy(&z,&v,4);u=z>>16;
 }};
 auto calc=[&](int arm){
  #pragma omp parallel num_threads(8)
  {
   for(auto&a:ms){
    auto&m=*a.m;
    #pragma omp for schedule(dynamic,1)
    for(int j=0;j<int(m.tiles.size());j++){
     auto&t=m.tiles[j];float*y=a.y[arm].data()+t.first;
     if(!arm)raw(a.weights.data()+size_t(t.first)*m.c,a.x.data(),y,m.c,t.rows);
     else execute(arm==1?m.pick:2,t,m.col.data(),workers[omp_get_thread_num()],a.x.data(),y);
    }
   }
  }
 };
 auto verify=[&](){for(auto&a:ms)for(int k=1;k<3;k++)check(!memcmp(a.y[0].data(),a.y[k].data(),4*a.m->r));};
 input(1);for(int k=0;k<3;k++)calc(k);verify();
 cout<<"trial,order,seed,weights,bytes,bf_ms,dx_ms,fixed_ms,matched\n";
 string perm[]={"012","210","120","021","201","102"};
 for(int i=0;i<30;i++){
  int seed=63300+i;input(seed);double times[3];auto order=perm[i%6];
  for(char a:order){
   double start=omp_get_wtime();
   for(int j=0;j<3;j++)calc(a-'0');
   times[a-'0']=(omp_get_wtime()-start)*1000/3;
  }
  verify();cout<<i<<","<<order<<","<<seed<<","<<total<<","<<bytes;
  for(double t:times)cout<<","<<setprecision(12)<<t;
  cout<<",1"<<endl;
 }
}
