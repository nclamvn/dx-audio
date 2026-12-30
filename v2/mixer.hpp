// DX-Audio V2, 24 Dec 2026. Additional context model for packMP3, LGPL-3.0-or-later.
// All inference is integer-only, even when encoding an entirely new input.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "tables.hpp"
namespace dx {
static inline int cap(int x,int v){return x<0?0:x>v?v:x;}
static inline int group(int x){return x<=2?x:x<=5?3:x<=9?4:5;}
static const int N=20, W=18;
struct Count { uint16_t c[2]; };
// Online piecewise linear probability calibration in the log-odds domain.
struct Cal {
  int pred[49];
  Cal(){for(int i=0;i<49;i++)pred[i]=sigmoid[i*128]*256;}
  int model(int bin,int frac){
     return ((128-frac)*pred[bin]+frac*pred[bin+1])>>15;
  }
  void train(int target,int bin,int frac,int rate){
     pred[bin]+=int(int64_t((target<<24)-pred[bin])*(128-frac)/(1<<(rate+7)));
     pred[bin+1]+=int(int64_t((target<<24)-pred[bin+1])*frac/(1<<(rate+7)));
  }
};
static Cal calibrate[128][9];
static Count counts[N][1<<W];
static int64_t weights[4096][N+1];
static unsigned char prevmag[2][2][580],prevsgn[2][2][580];
static unsigned char hist[2][2][580], lastsign[2][2][580];
static inline unsigned key(unsigned x,unsigned y,unsigned z=0,unsigned t=0){
 return ((x*601+y)*601+z)*601+t;
}

// An order-8 symbol history, shared by all bands within a channel.
// The predictor reads only earlier symbols, even across frame boundaries.
struct Match {
 static const unsigned mask=(1u<<21)-1;
 unsigned char buffer[mask+1];
 unsigned table[1u<<19], ptr, ref, run;
 uint64_t window;
 int next() {
    unsigned idx=(window*11400714819323198485ULL)>>45;
    if(!run) ref=table[idx];
    table[idx]=ptr+1;
    if(!ref || ptr+1-ref>mask) {run=0;ref=0;return 0;}
    return buffer[(ref-1)&mask];
 }
 void add(int symbol){
    if(ref && symbol==buffer[(ref-1)&mask]){++ref;if(run<512)++run;}
    else run=0;
    window=(window<<8)|unsigned(symbol);
    buffer[(ptr++)&mask]=symbol;
 }
};
static Match matches[2];
static const unsigned extraCount = 576;
static uint16_t leftExtra[extraCount];

// A final count1 group can cover positions 574..577. In the published
// V2 build, the last two words overlapped the start of the match history.
// Model that shared state explicitly in both directions (issue #1).
static inline unsigned char *extraTail(unsigned p) {
    if (p != extraCount && p != extraCount + 1) {
        fputs("DX-Audio V2: invalid coefficient position\n", stderr);
        exit(EXIT_FAILURE);
    }
    return matches[0].buffer + 2 * (p - extraCount);
}
static inline int getExtra(unsigned p) {
    if (p < extraCount) return leftExtra[p];
    const unsigned char *b = extraTail(p);
    return b[0] | (int(b[1]) << 8);
}
static inline void setExtra(unsigned p, uint16_t value) {
    if (p < extraCount) {
        leftExtra[p] = value;
        return;
    }
    unsigned char *b = extraTail(p);
    b[0] = value & 255;
    b[1] = value >> 8;
}

struct Mixer {
 int valmag,look,confidence,ms,rough,ratio,L,expect,confidenceBand;
 unsigned ctx[N];int scale,base,gain,band,kind,pos,curr,near1,near2,other,avg,ca,channel,bl,ind,relative;
 unsigned char* old;unsigned char* signs;
 void start(int c,int f,int p,int lim,int table,int mag,int past,int av,int prevsign,
            unsigned char *v, unsigned char* left, unsigned char* leftSign,
            mp3Frame* frame,int gr,unsigned char **sfs,int sr,bool sign){
    channel=c;valmag=mag;
    if(!sign){
       if(!c)setExtra(p,0);
       look=matches[c].next();int r=matches[c].run;
       confidence=r<2?r:r<5?2:r<10?3:r<24?4:r<64?5:6;
    }
    ms=(f&2)!=0;bl=f&1;pos=p;kind=sign?2:(table>=32?1:0);
    old=hist[c][bl];signs=lastsign[c][bl];
    const int *bounds=bandwidth_bounds[MP3_V1_0][sr];band=0;
    while(band<21 && p>=bounds[band+1])++band;
    auto energy=[&](int k){
      granuleInfo *g=frame->granules[k][gr];
      int sf=(!bl && band<21)?(sfs[k][band]+g->preemphasis*preemphasis_table[band]):0;
      return g->global_gain-(2<<g->coarse_scalefactors)*sf;
    };
    int gc=energy(c);gain=cap((gc-100)/5,31);
    int delta=c?cap(gc-energy(0)+12,24):12;
    const int factor[]={1218,1069,939,825,724,636,558,490,431,378,332,292,256,225,197,173,152,134,117,103,91,79,70,61,54};
    ratio=factor[delta];int predict=c?cap((left[p]*factor[delta]+128)>>8,15):old[p];
    int spread=0,opp=0,agree=0;
    if(c)for(int j=p+1;j<lim && j<=p+8;j++){
      spread+=cap((abs(int(v[j])*256-left[j]*factor[delta])+128)>>8,6);
      if(v[j] && left[j]){opp++;agree+=int(signs[j]==leftSign[j]);}
    }
    int match=cap(opp-3*(opp-agree)+3,9);
    int noise=cap((spread+1)/3,8);
    int nearerr=0,close=0;
    if(c)for(int j=p+1;j<lim && j<=p+3;j++){
      int residual=int(v[j])*256-left[j]*factor[delta];
      nearerr+=residual;close+=abs(residual);
    }
    int bias=cap(nearerr/160+4,8);
    int quality=cap(spread+4*(opp-agree),10);
    int around=0;
    if(c)for(int j=p>4?p-4:0;j<576 && j<=p+4;j++)around+=left[j];
    int energy2=group((around+4)/9);
    int frac=c?cap(((left[p]*factor[delta]+128)>>6)-4*predict,3):0;
    int m2=prevmag[c][bl][p];
    int s2=prevsgn[c][bl][p];
    int st=signs[p]+2*(sign ? prevsgn[c][bl][p]:s2);
    int prev=p+1<lim?v[p+1]:0, prev2=p+2<lim?v[p+2]:0;
    int oth=c?left[p]:old[p];
    int side=c?left[p+1]:old[p+1];
    int diff=cap(prev-side+3,6);
    int total=0;
    for(int j=(p>4?p-4:0);j<=p+4 && j<576;j++)total+=old[j];
    int density=group((total+4)/9);
    int local=0;for(int j=p+1;j<=p+8 && j<lim;j++)local+=v[j];
    int smooth=cap((local+2)/4,20);
    int a=group(av),b=group(past),d=group(prev);
    int tc=table>=32?table:(table>=24?24:table>=16?16:table);
    int region=band/3;
    base=kind*2+c;
    relative=c && oth && leftSign[p]==1;
    if(!sign){
      ctx[0]=c?key(tc,f,quality,c):key(tc,f,group(m2),group(oth));ctx[1]=key(tc,a,b,c);
      ctx[2]=c?key(predict,frac,quality,region):key(tc,past,av,c);ctx[3]=key(tc,predict,c);
      ctx[4]=key(region,smooth,a,c);ctx[5]=key(tc,band,c);
      ctx[6]=key(p,bl,c);ctx[7]=key(band,gain,c);
      ctx[8]=c?key(energy2,noise,group(predict),match):key(region,density,d,c);ctx[9]=c?key(group(predict),frac,bias,noise):key(tc,prev,group(prev2),group(oth));
      ctx[10]=key(tc,predict,c?noise:group(old[p+1]),c);
      ctx[11]=key(predict,c?delta:av,region,c);
      ctx[12]=c?key(band,predict,energy2,c):key(band,oth,group(m2));ctx[13]=key(tc,smooth,density,c);
      ctx[14]=c?key(group(predict),match,quality,cap(close/160,8)):key(region,group(oth),group(m2),smooth);
      ctx[15]=key(region,predict,c?noise:a,c);
    }else{
      int u=group(mag),z=cap(oth*mag,20);
      int sd=c?prevsign:signs[p];
      int alt=p<1?0:left[p-1];
      int adj=p+1<lim?signs[p+1]:0;
      int adj2=p+2<lim?signs[p+2]:0;
      int leftnear=c && left[p+1]?leftSign[p+1]:0;
      ctx[0]=key(c,bl);ctx[1]=c?key(c,f,b):key(c,st,u,region);
      ctx[2]=key(c,past,prevsign,f);ctx[3]=key(c,predict,u,region);
      ctx[4]=key(c,past,mag);ctx[5]=key(c,z,band);
      ctx[6]=key(c,p,bl);ctx[7]=key(c,z,noise,match);
      ctx[8]=c?key(c,sd,u,match):key(c,adj+2*adj2,d,u);ctx[9]=key(c,band,gain);
      ctx[10]=key(c,region,z,noise);ctx[11]=key(c,z,group(side+alt),d);
      ctx[12]=c?key(c,z,quality,energy2):key(c,st,group(oth),band);ctx[13]=c?key(c,region,z,match):key(c,p,st,u);
      ctx[14]=c?key(c,energy2,z,region):key(c,region,adj,group(prev));ctx[15]=c?key(c,adj^leftnear,match,z):key(c,prevsign,group(oth),u);
    }
    
    int k=look>>1, flip=(look&1)^relative;
    int longsum=0;
    for(int i=p+1; i<lim && i<=p+16;i++) longsum+=v[i];
    int floor=group((longsum+8)>>4);
    if(!sign){
       ctx[16]=key(k,confidence,tc,c);
       ctx[17]=key(group(k),confidence,region,c);
       ctx[18]=key(band,floor,smooth,bl);
       ctx[19]=key(band,group(old[p]),density,group(m2));
       if(c && ms){
          ctx[0]=key(tc,f,density,floor);
          ctx[2]=key(tc,group(oth),floor,a);
          ctx[8]=key(region,density,d,energy2);
          ctx[9]=key(tc,prev,group(prev2),group(old[p]));
          ctx[11]=key(band,group(oth),smooth,gain);
          ctx[14]=key(region,group(old[p]),group(m2),smooth);
       }
    }else{
       ctx[16]=key(flip,confidence,k==mag,c);
       ctx[17]=key(flip,confidence,group(k),group(mag));
       ctx[18]=key(region,st,group(mag),p&1);
       ctx[19]=key(group(mag),group(oth),group(m2),st);
    }
    ca=(c&&!ms?group(predict):group(smooth/2));ind=region;
    rough=quality;L=oth;confidenceBand=confidence;
 }
 template<bool enc> inline int bit(aricoder* ar,int target,int node){
    int x[N+1];Count* state[N];
    int cat=base*16+node;int64_t* w=weights[cat];int64_t* w2=weights[128+cat*6+ca];
    int64_t* w3=weights[960+cat*8+ind];
    int64_t* w4=weights[2048+cat*10+confidenceBand];
    int64_t sum=0;
    for(int k=0;k<N;k++){
       unsigned hash=(ctx[k]+unsigned(cat)*0x9e3779b9u)*0x85ebca6bu;
       hash^=hash>>16;
       Count* r=&counts[k][hash>>(32-W)];state[k]=r;
       x[k]=lncount[r->c[1]]-lncount[r->c[0]];
       sum+=int64_t(x[k])*(w[k]+w2[k]+w3[k]+w4[k]+3277LL*1024);
    }
    x[N]=256;sum+=256LL*(w[N]+w2[N]+w3[N]+w4[N]);
    int idx=cap(int(sum/67108864)+3072,6144);
    int bin=cap(idx>>7,47),frac=idx-128*bin;
    Cal &a=calibrate[cat][0],&b=calibrate[cat][ind+1];
    unsigned pr=1+cap((2*sigmoid[idx]+a.model(bin,frac)+b.model(bin,frac))/4-1,65534);symbol s={0,0,65536};
    int y=enc?target:(ar->decode_count(&s)<pr);
    s.low_count=y?0:pr;s.high_count=y?pr:65536;
    if(enc)ar->encode(&s);else ar->decode(&s);
    a.train(y,bin,frac,8);b.train(y,bin,frac,8);
    int err=65536*y-sigmoid[idx];
    for(int k=0;k<=N;k++){
      int update=err*x[k];
      w[k]+=update/(1<<11);w2[k]+=update/(1<<10);w3[k]+=update/(1<<10);w4[k]+=update/(1<<11);
      if(k==N)break;
      Count *r=state[k];
      if(++r->c[y]>=255){r->c[0]>>=1;r->c[1]>>=1;}
    }
    return y;
 }

 // Encode right-channel escape coefficients by their distance from the gain-scaled left coefficient.
 template<bool enc> inline int extension(aricoder *ar,int value,int bits){
    int pred=cap(((15+getExtra(pos))*ratio+128)/256-15,(1<<bits)-1);
    int magbits=0;for(int i=pred;i;i>>=1)magbits++;
    base=6;ca=group(rough);ind=band/3;confidenceBand=cap(magbits,9);
    int out=0;
    for(int j=bits-1;j>=0;j--){
       int pivot=out+(1<<j);
       int dist=cap(16+((pred-pivot)*8+(1<<j)/2)/(1<<j),32);
       int shift=cap(magbits-j+6,12);
       int rg=cap((ratio+32)/64,12);
       ctx[0]=key(j,bits);ctx[1]=key(shift,dist);
       ctx[2]=key(j,dist);ctx[3]=key(rough,dist);
       ctx[4]=key(dist,band/3);ctx[5]=key(magbits,shift);
       ctx[6]=key(rg,shift,dist);ctx[7]=key(band,gain);
       ctx[8]=key(j,magbits,rough);ctx[9]=key(shift,dist,rough);
       ctx[10]=key(shift,dist,group(rough),rg);ctx[11]=key(dist,magbits);
       ctx[12]=key(band,shift,dist);ctx[13]=key(rg,dist);
       ctx[14]=key(dist,shift,bits);ctx[15]=key(dist,magbits,rg);
       ctx[16]=key(pivot,dist);ctx[17]=key(bits,shift);
       ctx[18]=key(pred,pivot);ctx[19]=key(out==0,dist,rough);
       out|=bit<enc>(ar,(value>>j)&1,j)<<j;
    }
    return out;
 }
 template<bool enc> inline int code(aricoder *ar,int val,int table,bool sign){
    if(sign){
      int u=bit<enc>(ar,val^relative,0)^relative;signs[pos]=u;matches[channel].add((valmag<<1)|u);return u;
    }
    int limit=table>=32?1:table<2?1:table<4?2:table<=6?3:table<=9?5:table<=12?7:15;
    int lo=0,hi=limit,node=0;
    while(lo<hi){
       int pivot=lo==0?1:lo==1?2:lo==2 && hi>=4?4:lo==4 && hi>=8?8:(lo+hi+1)/2;
       int id=pivot-1;
       if(bit<enc>(ar,val>=pivot,id))lo=pivot;else hi=pivot-1;
       ++node;
    }
    prevmag[channel][bl][pos]=old[pos];prevsgn[channel][bl][pos]=signs[pos];old[pos]=lo;if(!lo){signs[pos]=0;matches[channel].add(0);}return lo;
 }
};
}
