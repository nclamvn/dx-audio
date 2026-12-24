// DX-Audio V3.2, LGPL-3.0-or-later. Included in namespace dx.
// Statistics are local to a single native process and rebuilt during decoding.
static const int variant32=[](){
    int m=lab::param("DX32_MODE");
    if(m!=0&&m!=1&&m!=2&&m!=3&&m!=5&&m!=6&&m!=7&&m!=10&&m!=14&&m!=22&&m!=38)exit(4);
    return m;
}();
static inline int share32(int a,int b,int n=8){
    a=abs(a); b=abs(b);
    return a+b?n*a/(a+b):0;
}
static inline int side32(int a,int b){
    return !a||!b?0:1+((a<0)!=(b<0));
}
struct Memory32 {
    int last[2],dev[2],level[2];
    void learn(int e,int y){
        last[1]=last[0]; last[0]=e;
        for(int k=0;k<2;k++){
            int d=k?32:4;
            dev[k]+=(abs(e)*64-dev[k])/d;
            level[k]+=(abs(y)*64-level[k])/d;
        }
    }
};
// Fits a correction of the long RLS forecast in Q4, via normalized LMS.
// Negating every observation negates the input and error together.
struct Correction32 {
    int w[8],loss;
    int predict(const int *x)const{
        int s=0;
        for(int i=0;i<8;i++)s+=x[i]*w[i];
        return bound(s/2048,192);
    }
    void fit(const int *x,int e,int shift){
        int d=1024;
        for(int i=0;i<8;i++)d+=x[i]*x[i];
        for(int i=0;i<8;i++)w[i]=bound(w[i]+(shift?128:768)*e*x[i]/d,4096);
        loss+=(abs(e)*64-loss)/16;
    }
};
static Memory32 memory32[2][2][582];
static Correction32 adapt32[2][2][580][2];
struct Residual32 {
    int x[8],forecast[2],mu,sigma,conf,agreement,trend,winner,scale;
    Memory32 *line;
    Correction32 *model;
    void predict(int ch,int block,int p,int lim,const Extras& a){
        line=&memory32[ch][block][p];model=adapt32[ch][block][p];
        x[0]=line->last[0]; x[1]=line->last[1];
        x[2]=p+1<lim?line[1].last[0]:0; x[3]=p+2<lim?line[2].last[0]:0;
        x[4]=a.rapid-a.yhat; x[5]=a.t-a.yhat;
        x[6]=a.yhat; x[7]=a.xt[0]*16;
        // All predictors and observations are in units of 1/16.
        int mode=variant32&3;
        if(mode&1)forecast[0]=a.yhat+model[0].predict(x);
        if(mode&2)forecast[1]=a.yhat+model[1].predict(x);
        winner=mode==3?(model[1].loss<=model[0].loss):mode-1;
        mu=forecast[winner];
        sigma=line->dev[winner]/64;
        scale=share32(line->dev[0],line->dev[1]);
        trend=side32(x[0],mu)*3+side32(x[2],mu);
        agreement=side32(mu,a.rapid)*3+side32(mu,a.yhat);
        conf=share32(mu*64,line->dev[winner],16);
    }
    void learn(int y,int orig){
        for(int k=0;k<2;k++)if(variant32&(1<<k))model[k].fit(x,y*16-forecast[k],k);
        line->learn(y*16-orig,y*16);
    }
    void contexts(unsigned *out,int &used,int mag,int rel,int region,bool sign,int bl){
        auto add=[&](unsigned q){out[used++]=q;};
        int v=cap((abs(mu)+3)/6,24),s=cap(sigma/4,18);
        int q=share32(line->dev[winner],line->level[winner],12);
        // Matched unnormalised ablation. Same correction and mixer slots.
        if(variant32&32){
            q=s;conf=v;trend=group(abs(x[0])/8);scale=group(abs(x[2])/8);
            agreement=group(abs(x[4])/8);
            sigma=10;
        }
        if(sign){
            int parity=(mu<0)^rel;
            add(key(parity,conf,group(mag),q));
            add(key(parity,conf,agreement,region));
            add(key(parity,conf,trend,bl));
            add(key(parity,conf,scale,group(mag)));
        }else{
            add(key(v,q,s,bl));add(key(v,conf,scale,region));
            add(key(v,s,agreement,region));add(key(v,s,trend,bl));
        }
    }
};
