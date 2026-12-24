// DX-Audio V3.3 • LGPL-3.0-or-later. Inside namespace dx.
// Only the profile and already decoded history determine the next probability.
namespace sw {
static const int variant=lab::param("DX33_MODE");
static const bool measure=cost31::scan;
static const int Q=4096;
struct Costs {
    unsigned short bits[65537];
    Costs(){
        for(unsigned f=1;f<=65536;f++){
            int k=31-__builtin_clz(f);
            uint64_t x=uint64_t(f)<<(31-k);
            int v=(16-k)*Q;
            for(int i=Q/2;i;i>>=1){
                x=(x*x)>>31;
                if(x>=4294967296ULL){x>>=1;v-=i;}
            }
            bits[f]=(unsigned short)(v>65535?65535:v);
        }
    }
};
static const Costs costs;
struct Record {
    long long events,off,ramp,on;
    double base,fixed,mixed;
};
static Record report[4];
struct Dump {
    ~Dump(){
        if(!measure)return;
        for(int k=0;k<4;k++){
            const auto &a=report[k];
            fprintf(stderr,"\nB33 %d %lld %lld %lld %lld %.8f %.8f %.8f\n",
                    k,a.events,a.off,a.ramp,a.on,a.base,a.fixed,a.mixed);
        }
    }
};
static Dump dump;
// Capped running log-likelihood ratio in bits/4096. Forget old evidence.
struct Gate {
    int credit;
    int weight()const{return cap(credit/32,256);}
    void add(int delta){credit=bound(credit-credit/8192+delta,32*Q);}
};
static Gate gate[96][16];
struct alignas(64) Row { int w[16]; };
static Row local[96][64];
static int inv[65536];
struct Invert {
    Invert(){
        int j=1;
        for(int p=1;p<65536;++p){
            while(j<6144 && sigmoid[j]<p)++j;
            inv[p]=j;
        }
    }
};
static Invert invert;
struct Choice {
    int p,q,z,wt,tag,raw,mode,x[16];
    Gate *g;
    Row *a;
    int propose(int cat,int node,int base,int pr,int idx,int ca,int region,int band,
                int quality,int sigma,int conf,int mag,int rough,int ms,int block,
                int *orig,int len,int pos,int rel,int ratio,const Extras &ex,const Residual32 &r){
        tag=base>=6?3:base>=4?2:node?1:0;
        p=pr;
        if(tag==3){wt=0;return q=z=p;}
        mode=variant&7;
        int ch=base&1;
        int type=tag==2?group(mag):ca;

        int id=mode==1?type+6*cap(sigma/4,9):mode==2?type+6*cap(quality,9):mode==3?type+6*cap(conf/2,8):
               mode==4?type+6*cap(sigma/8,4):mode==5?band+22*block:
               mode==6?region*6+type:type+6*cap(sigma/8,4);
        if(mode==7 && tag==2)id=type+6*cap(sigma/8,4)+30*(pos&1);
        a=local[cat]+id;
        int l=inv[pr],sg=rel?-1:1;
        int u=16*(node+1)-8;
        auto feat=[&](int v){return bound(tag==2?v*sg*12:(abs(v)-u)*12,640);};
        int sd=sigma+5;
        x[0]=256; x[1]=bound(l-3072,640);
        x[2]=feat(r.mu); x[3]=feat(ex.yhat);
        x[4]=feat(ex.rapid);x[5]=feat(ex.t);
        x[6]=ch?feat(ex.c):0;
        x[7]=ch?feat((first[pos]*ratio)/16):0;
        if(tag==2){
            x[8]=orig[0];x[9]=orig[1];x[10]=orig[2];x[11]=orig[3];
            x[12]=feat(16*ex.xt[6]);x[13]=feat(16*ex.xt[0]);
            x[14]=feat(r.x[0]);x[15]=feat(r.x[2]);
        }else{
            x[8]=bound((abs(r.mu)-u)*256/sd,640);
            x[9]=bound((abs(ex.yhat)-u)*256/sd,640);
            x[10]=bound((sigma-u)*12,640);
            x[11]=bound((ex.mu*4-u)*12,640);
            x[12]=feat(16*ex.xt[6]);x[13]=feat(16*ex.xt[0]);
            x[14]=bound((abs(r.x[0])-u)*12,640);
            x[15]=bound((abs(r.x[2])-u)*12,640);
        }
        int64_t sum=0;
        for(int j=0;j<16;j++)sum+=int64_t(x[j])*a->w[j];
        int d=bound(int(sum/67108864),1024);
        raw=1+cap(pr+sigmoid[cap(l+d,6144)]-sigmoid[l]-1,65534);
        q=(pr+3*raw+2)/4;
        int partition=tag==2?group(mag):region+8*block;
        g=&gate[cat][partition];
        wt=variant&16?256:g->weight();
        z=p+(q-p)*wt/256;
        return z;
    }
    void update(int y,int *,int){
        int fp=y?p:65536-p,fq=y?q:65536-q;
        if(tag!=3){
            g->add(int(costs.bits[fp])-costs.bits[fq]);
            int err=65536*y-raw;
            int div=(variant&32)?(variant&8?128:256):(variant&8?512:1024);
            for(int j=0;j<16;j++){
                int grad=x[j]*err;
                a->w[j]=bound(a->w[j]+(div==512?grad/512:div==256?grad/256:div==128?grad/128:grad/1024),1<<27);
            }
        }
        if(measure){
            Record &v=report[tag]; v.events++;v.off+=wt==0;v.on+=wt==256;v.ramp+=wt!=0&&wt!=256;
            v.base+=std::log2(65536./fp);v.fixed+=std::log2(65536./fq);
            v.mixed+=std::log2(65536./(y?z:65536-z));
        }
    }
};
}
