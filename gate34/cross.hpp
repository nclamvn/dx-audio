// DX-Audio V3.4. LGPL-3.0-or-later. Included in namespace dx.
// Causal state: X is the completed first channel, Y the second, coded high to low.
namespace joint {
inline const int config=lab::param("DX34_MODE");
inline const bool paired=config&1;
inline const bool split=config&2;
inline const bool compact=config&4;
inline const bool useSlope=config&8;
struct Gram {
    int xx=0,xy=0,yy=0;
    void add(int x,int y){xx+=x*x;xy+=x*y;yy+=y*y;}
    // Signed squared cosine, quantised in sevenths. Zero means insufficient support
    // or weak coherence. Products are bounded for 12 pairs with |value| <= 15.
    int coherence() const {
        return !xx||!yy?0:((xy<0?-1:1)*int(7LL*xy*xy/(xx*yy)));
    }
    int slope(int x) const {return xx?bound(16*x*xy/xx,480):0;}
    int balance()const{return (xx+yy)?(14*xx/(xx+yy)):7;}
};
inline Recursive<true> separate[2][578];
struct Pair {
    int jx[10],sg,coh,bal,est,cls,partner;
    Recursive<true>* rls;
    void predict(int c,int b,int p,int ms,int limit,Extras &e){
        cls=split?ms:0;
        if(!c)return;
        auto &s=series[1][b];
        int *v=s.now;
        partner=first[p];
        rls=cls?&separate[b][p]:&s.rapid[p];
        for(int i=0;i<10;i++)jx[i]=e.xt[i];
        if(paired){
            // Current X, its two neighbours and the last observed X at the same line.
            jx[4]=partner;jx[5]=p?first[p-1]:0;jx[8]=first[p+1];jx[9]=series[0][b].recent[1][p];
            Gram g;
            for(int i=p+1;i<limit && i<=p+12;i++)g.add(first[i],v[i]);
            int v0=g.coherence();
            sg=v0<0;coh=abs(v0);bal=g.balance();est=g.slope(partner);
        }
        if(paired||cls){
            e.rapid=rls->score(jx);e.rapidQ=rls->quality();e.rapidNoise=cap(rls->error/64,20);
        }
    }
    void keys(unsigned* z,int mag,int rel,int region,int tc,int sign,const Extras &e){
        if(paired){
            int parity=(e.rapid<0)^rel,v=group(abs(partner)),q=group((abs(est)+8)/16);
            int strength=cap(abs(e.rapid)*2/(e.rapidNoise+2),15);
            if(sign){
                z[20]=key(sg,coh,group(mag),v);
                z[21]=key(parity,strength,coh,group(mag));
                z[22]=key(parity,e.rapidQ,(e.yhat<0)^rel,sg+2*(coh>=4));
                z[23]=key(sg,coh,bal,partner!=0);
                z[24]=key((est<0)^rel,q,coh,v);
                z[25]=key(parity,group(mag),v,region);
            }else{
                z[20]=key(q,coh,v,tc);
                z[21]=key(cap((abs(est)+4)/8,24),coh,region,cls);
                z[22]=key(v,bal,coh,tc);
                z[23]=key(q,coh,group(abs(e.rapid)/16),e.rapidQ);
                z[24]=key(group(abs(e.rapid)/16),v,coh,cls);
                z[25]=key(v,coh,region,group(abs(e.yhat)/16));
            }
        }
        if(cls)for(int i=20;i<32;i++)z[i]^=0x517cc1b7u;
    }
};
struct Ledger {
    long long n[3][2][4]={};
    double bits[3][2][4]={};
    void record(int mode,int ch,int kind,int freq){
        n[mode][ch][kind]++;
        bits[mode][ch][kind]+=std::log2(65536./freq);
    }
    ~Ledger(){
        if(!cost31::scan)return;
        for(int m=0;m<3;m++)for(int c=0;c<2;c++)for(int k=0;k<4;k++)
         if(n[m][c][k])fprintf(stderr,"\nJ34 %d %d %d %lld %.9f\n",m,c,k,n[m][c][k],bits[m][c][k]);
    }
};
inline Ledger ledger;
}
