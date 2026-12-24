// Additional causal predictors for DX-Audio 3.1. LGPL-3.0-or-later.
// Included in namespace dx. No access to undecoded values.
static const int mode=[](){const char* m=getenv("DX31_MASK");return m?atoi(m):7;}();
static inline int bound(int v,int a){return v < -a ? -a : v>a?a:v;}
// Per-line normalized LMS, signed values in quantizer units, Q12 weights.
// A reversal of the polarity of all input channels negates the prediction.
template<int D> struct Filter {
    int w[D],error,amp;
    int score(const int* x)const {
        int s=0;
        for(int i=0;i<D;++i)s+=w[i]*x[i];
        return bound(s/256,480);  // Q4
    }
    void learn(const int* x,int prediction,int y){
        int n=10;
        for(int i=0;i<D;++i)n+=x[i]*x[i];
        int e=y*16-prediction;
        for(int i=0;i<D;++i) w[i]=bound(w[i]+32*e*x[i]/n,8192);
        error+=(abs(e)*16-error)/16;
        amp+=(abs(y)*256-amp)/16;
    }
    int quality()const{return cap((error+64)*4/(amp+64),8);}
};
// Leaky recursive least squares with symmetric updates, reset every 96 samples.
// The reset caps the condition number even for a line which is always zero.
// Quantized Q4 predictions are the only outputs seen by the mixer.
template<bool shortTerm> struct Recursive {
    static constexpr int D=10;
    double P[D][D],w[D];
    int n,error,amp;
    int score(const int* x) {
        if(n%(shortTerm?36:96)==0){
            for(int i=0;i<D;i++){
                w[i]=0;
                for(int j=0;j<D;j++)P[i][j]=i==j?0.125:0.;
            }
        }
        double y=0;
        for(int i=0;i<D;i++)y+=w[i]*x[i];
        return y>30?480:y< -30?-480:int(y*16);
    }
    void learn(const int* x,int y,int prediction){
        double u[D],d=shortTerm?.8125:.953125,e=y;
        for(int i=0;i<D;++i){
            double v=0;
            for(int j=0;j<D;++j)v+=P[i][j]*x[j];
            u[i]=v;d+=v*x[i];e-=w[i]*x[i];
        }
        double inv=1./d;
        for(int i=0;i<D;++i){
            double k=u[i]*inv;
            w[i]+=k*e;
            for(int j=0;j<=i;++j){
                double a=(P[i][j]-k*u[j])*(shortTerm?16./13.:64./61.);
                P[i][j]=a;if(i!=j)P[j][i]=a;
            }
        }
        ++n;error+=(abs(16*y-prediction)*16-error)/8;
        amp+=(abs(y)*256-amp)/8;
    }
    int quality()const{return cap((error+64)*6/(amp+64),10);}
};
struct Series {
    int recent[4][584],now[584];
    Filter<8> time[578];
    Recursive<false> line[578];
    Recursive<true> rapid[578];
    Filter<5> stereo[578];
    void finish(){
        memcpy(recent[3],recent[2],sizeof now);
        memcpy(recent[2],recent[1],sizeof now);
        memcpy(recent[1],recent[0],sizeof now);
        memcpy(recent[0],now,sizeof now);
        memset(now,0,sizeof now);
    }
};
static Series series[2][2];
static int first[584];
static void finishLine(int c,int b){
    Series &s=series[c][b];
    if(!c)memcpy(first,s.now,sizeof first);
    s.finish();
}
struct Extras {
    int xt[10],rapid,rapidQ,rapidNoise,yhat,qual,noise,xc[5],t,c,q,r,spread,activity,mu,lum,hits;
    void predict(int ch,int block,int p,int ratio){
        Series& s=series[ch][block];int* v=s.now;
        if(mode&2){
            int *a=s.recent[0],*b=s.recent[1];
            xt[0]=a[p];xt[1]=p?a[p-1]:0;xt[2]=a[p+1];xt[3]=b[p];
            xt[4]=s.recent[2][p];xt[5]=s.recent[3][p];xt[6]=v[p+1];xt[7]=v[p+2];
            xt[8]=p?b[p-1]:0;xt[9]=b[p+1];
            yhat=s.line[p].score(xt);qual=s.line[p].quality();
            noise=cap(s.line[p].error/64,20);
            rapid=s.rapid[p].score(xt);rapidQ=s.rapid[p].quality();
            rapidNoise=cap(s.rapid[p].error/64,20);
            t=s.time[p].score(xt);q=s.time[p].quality();
        }
        if((mode&1)&&ch){
            xc[0]=first[p];xc[1]=p?first[p-1]:0;xc[2]=first[p+1];
            xc[3]=v[p+1];xc[4]=v[p+2];
            c=s.stereo[p].score(xc);r=s.stereo[p].quality();
            spread=hits=0;
            for(int i=p+1;i<=p+12 && i<576;++i){
                int e=abs(256*v[i]-first[i]*ratio);
                spread+=cap(e>>6,20);
                hits+=e<128 && first[i]!=0;
            }
        }
        if(mode&4){
            int total=0,peak=0,active=0,n=0;
            for(int i=p+1;i<=p+12 && i<576;++i){
                int a=abs(v[i]);total+=a;active+=a!=0;if(a>peak)peak=a;++n;
            }
            mu=cap(total*4/(n+1),31);
            activity=active/2;
            lum=cap((peak*8)/(1+total),7);
        }
    }
    void update(int ch,int block,int p,int y){
        Series& s=series[ch][block];s.now[p]=y;
        if(mode&2){s.time[p].learn(xt,t,y);s.line[p].learn(xt,y,yhat);s.rapid[p].learn(xt,y,rapid);}
        if((mode&1)&&ch)s.stereo[p].learn(xc,c,y);
    }
    void contexts(unsigned *ctx,int &count,int ch,int p,int mag,int rel,int region,int bl,int ms,int ratio,int sign,int tc,int gain,int smooth,int past){
        auto add=[&](unsigned x){ctx[count++]=x;};
        if((mode&1)&&ch){
            int z=abs(first[p]),predict=cap((z*ratio+128)>>8,15);
            int err=cap((spread+2)/6,12),good=cap(hits,5);
            int u=group(abs(c)/16),parity=(c<0)^rel;
            if(sign){
                add(key(parity,u,r,group(mag)));
                add(key(ms,err,good,z!=0));
                add(key(group(z),group(mag),region,err));
                add(key(parity,good,r,ms));
                add(key(group(z),group(mag),cap(spread,8),r));
                add(key(parity,group(abs(c)/8),z!=0,region));
            }else{
                add(key(predict,err,good,ms));
                add(key(predict,cap(spread,10),r,ms));
                add(key(u,r,ms,region));
                add(key(predict,good,tc,ms));
                add(key(predict,cap(spread/3,15),ratio/32,ms));
                add(key(cap(abs(c)/12,18),r,group(predict),ms));
            }
        }
        if(mode&2){
            int u=group((abs(t)+8)/16),parity=(t<0)^rel;
            int local=group((abs(xt[0])+abs(xt[1])+abs(xt[2])+1)/3);
            int v=cap(abs(t)/6,12);
            int h=cap((abs(yhat)+4)/8,24);
            int z=group((abs(yhat)+8)/16);
            int predicted=(yhat<0)^rel;
            int agree=(t<0)==(yhat<0);
            int strength=cap(abs(yhat)*2/(noise+2),15);
            int a=(rapid<0)^rel,l=cap(abs(rapid)*2/(rapidNoise+2),15);
            int g=group((abs(rapid)+8)/16);
            if(sign){
                add(key(a,g,rapidQ,group(mag)));
                add(key(a,l,group(mag),region));
                add(key(a,predicted,qual,rapidQ));
                add(key(a,l,agree,predicted));
                add(key(predicted,strength,l,a));
                add(key(a,g,local,group(mag)));
            }else{
                add(key(g,rapidQ,region,tc));
                add(key(g,rapidNoise,bl,ch));
                add(key(g,rapidQ,z,qual));
                add(key(g,group(rapidNoise),local,region));
                add(key(cap(abs(rapid)/8,20),rapidQ,tc,ch));
                add(key(u,z,g,rapidQ));
            }
            if(sign){
                add(key(predicted,strength,group(mag),qual));
                add(key(predicted,strength,region,agree));
                add(key(predicted,z,qual,group(mag)));
                add(key(predicted,h,agree,q));
                add(key(predicted,group(mag),agree,qual));
                add(key(predicted,z,local,group(mag)));
            }else{
                add(key(z,qual,region,tc));
                add(key(h,noise,bl,ch));add(key(h,qual,u,agree));
                add(key(h,group(noise),local,region));
                add(key(h,qual,tc,ch));add(key(u,z,qual,q));
            }
            if(sign){
                add(key(parity,v,q,group(mag)));
                add(key(parity,u,region,q));
                add(key(parity,v,group(mag),bl));
                add(key((xt[0]<0)^rel,(xt[3]<0)^rel,group(mag),group(abs(xt[0]))));
                add(key((xt[6]<0)^rel,(xt[7]<0)^rel,group(abs(xt[6])),group(mag)));
                add(key(parity,u,q,ch));
                add(key(parity,v,local,region));
                add(key(parity,q,group(mag),p&1));
            }else{
                add(key(u,q,tc,ch));add(key(v,q,region,bl));
                add(key(v,q,local,group(smooth/2)));
                add(key(local,group(abs(xt[3])),group(abs(xt[0])),region));
                add(key(group(abs(xt[6])),group(abs(xt[1])),group(abs(xt[2])),local));
                add(key(cap(abs(t)/12,16),q,gain/4,ch));
                add(key(region,local,tc,bl));add(key(v,q,group(abs(xt[0])),tc));
            }
        }
        if(mode&4){
            int* v=series[ch][bl].now;
            if(sign){
                add(key((v[p+1]<0)^rel,group(mag),lum,activity));
                add(key((v[p+1]<0)^rel,group(abs(v[p+1])),group(mag),region));
                add(key((v[p+2]<0)^rel,group(mag),lum,p&1));
                add(key(lum,mu,region,ch));
                int pattern=0;
                for(int j=1;j<=3;j++)pattern=pattern*3+(v[p+j]==0?0:v[p+j]<0?1:2);
                add(key(pattern,group(mag),activity,region));
                add(key(pattern,group(abs(v[p+1])),lum,bl));
            }else{
                add(key(mu,lum,tc,bl));add(key(activity,mu,region,ch));
                add(key(mu,tc,p&1,ch));add(key(lum,group(abs(v[p+1])),mu,bl));
                add(key(activity,lum,past,region));add(key(mu,region,gain/3,bl));
            }
        }
    }
};
