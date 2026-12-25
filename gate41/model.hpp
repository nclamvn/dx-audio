// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once
#include "jpeg.hpp"

namespace trial {
using jpeg::Block;
using jpeg::width;
using dx::Key;
using dx::require;
using wire::Bytes;

inline Key mix(Key a, Key b) { return a*65537U+b; }
inline int nnz(const Block& a) {
    int n=0;
    for (int k=1; k<64; ++k) n+=a[k]!=0;
    return n;
}
inline int scale(int v) {
    return v<8 ? v : 8+(width(v)-4)*2+((v>>(width(v)-2))&1);
}
inline int sym(int x) { return (x>0)-(x<0); }

// Fixed-point projection of an adjacent boundary on one DCT axis.
// Missing higher frequencies of the current block are provisionally zero.
// When predicting DC, all of its AC coefficients are already available.
inline int project(const Block& prev, const Block& cur, const Block& q,
                   int pos, int step, bool dc) {
    constexpr int w[8]={256,355,334,301,256,201,139,71};
    int axis=(pos/step)&7;
    int64_t v=0;
    for (int i=0; i<8; ++i) {
        int k=pos+(i-axis)*step;
        int same=(dc || i<axis) && k!=pos ? cur[k] : 0;
        v+=int64_t(w[i])*q[k]*((i%2 ? -prev[k] : prev[k])-same);
    }
    const int d=w[axis]*q[pos];
    return std::clamp<int64_t>((v+(v<0 ? -d/2 : d/2))/d,-2047,2047);
}

struct Stats {
    Key ch, k, freq, dens, active, recent, near, level, adj, sign, hint, energy;
    dx::Context before(Key family, Key sub) const {
        // Each feature is computed exclusively from decoded symbols.
        Key p=mix(ch,freq), t=mix(ch,k), n=mix(near,level);
        Key base=mix(ch,sub), local=mix(dens,active);
        Key b=family==4 ? sign : mix(hint,level);
        dx::Context ctx{family,2,ch,0,mix(base,mix(freq,active/3))};
        ctx.keys={0,sub,base,mix(sub,freq),mix(sub,p),mix(sub,t),
                  mix(sub,dens),mix(base,active),mix(sub,local),mix(sub,recent),
                  mix(base,freq/2),mix(base,near),mix(base,level),mix(base,adj),
                  mix(sub,n),mix(sub,b),mix(sub,energy),mix(sub,mix(near,dens)),
                  mix(base,mix(freq,dens)),mix(base,mix(k,active)),
                  mix(sub,mix(energy,freq)),mix(sub,mix(energy,dens)),
                  mix(sub,mix(active,recent)),mix(base,mix(freq,hint)),
                  mix(base,mix(near,recent)),mix(base,mix(level,adj)),
                  mix(sub,mix(freq,adj)),mix(base,mix(n,b)),
                  mix(base,mix(active,b)),mix(base,mix(freq,b)),
                  mix(base,mix(local,near)),mix(base,mix(freq,mix(dens,n)))};
        return ctx;
    }
};

// Fixed mixture of the two V4.0 predictions at each binary decision.
// Low amplitude bits without a model use the uniform distribution.
class Model {
    dx::Predictor model_{dx::Order::natural};
    wire::Reader* source_;
    wire::Writer sink_;
    bool exchange(bool value, double p) {
        if (source_) return source_->read(p);
        sink_.write(value,p);
        return value;
    }
    bool bit(const Stats& f, Key kind, Key sub, bool value) {
        auto ctx=f.before(kind,sub);
        auto observed=model_.walk(ctx,[&](dx::Probabilities p,Key) {
            double prob=.88*p.logistic+.12*p.hierarchical;
            if (kind==4) prob=.8*prob+.1;
            return exchange(value,prob);
        });
        return observed.value;
    }

    // Binary length as a truncated unary code, followed by its mantissa.
    int positive(const Stats& f, Key kind, int v, int maxwidth) {
        int n=1;
        while (n<maxwidth && bit(f,kind,n,width(v)>n)) ++n;
        int x=1;
        for (int i=n-2; i>=0; --i) {
            bool y=(v>>i)&1;
            bool b=(i>=n-3 || kind==1) ? bit(f,kind+10,n*32+x,y) : exchange(y,.5);
            x=x*2+b;
        }
        return x;
    }

    void block(jpeg::Frame& frame,int c,int i,int x,int y,int prev,bool spatial) {
        auto& plane=frame.planes[c];
        const auto& q=frame.quant[plane.tq];
        const Block blank{};
        const bool hasL=spatial && x, hasU=spatial && y;
        const Block& l=hasL ? plane.blocks[i-1] : blank;
        const Block& u=hasU ? plane.blocks[i-plane.stride] : blank;
        const Block truth=source_ ? blank : plane.blocks[i];
        Block a{};
        int nl=nnz(l), nu=nnz(u);
        int mean=(nl+nu)/std::max(1,int(hasL)+int(hasU));
        Key ch=c!=0, density=scale(mean);
        Stats first{ch,0,0,density,density,0,Key(scale(nl)),Key(scale(nu)),
                    Key(width(nl-nu)),0,density,Key(width(q[0]))};
        int total=positive(first,1,nnz(truth)+1,7)-1;
        require(total>=0 && total<=63,"nonzero count");
        int left=total, gap=0, mass=0;
        Key history=0;
        for (int k=1; k<=63 && left; ++k) {
            int t=jpeg::zig[k], col=t&7, row=t/8;
            int v=truth[t], freq=row+col;
            int hv=hasL && col<=2 ? project(l,a,q,t,1,false) : 0;
            int vv=hasU && row<=2 ? project(u,a,q,t,8,false) : 0;
            int pred=col<row ? hv : row<col ? vv : (hv+vv)/2;
            int adjacent=(col ? std::abs(a[t-1]) : 0)+(row ? std::abs(a[t-8]) : 0);
            int size=std::abs(l[t])+std::abs(u[t]);
            Key signs=(sym(hv)+1)*3+sym(vv)+1;
            Stats f{ch,Key(k),Key(freq),Key(scale(left)),Key(scale(total)),
                    mix(history&7,std::min(gap,7)),Key(width(size)),Key(width(adjacent)),
                    Key(width(l[t])*16+width(u[t])),signs,Key(width(pred)),
                    Key(scale(mass/std::max(1,total-left)))};
            bool nonzero=left==64-k || bit(f,2,0,v!=0);
            history=history*2+nonzero;
            if (!nonzero) { ++gap; continue; }
            int mag=positive(f,3,std::abs(v),10);
            f.hint=width(mag);
            bool neg;
            if (row<=2 || col<=2) {
                f.adj=(sym(l[t])+1)*3+sym(u[t])+1;
                f.recent=mix(signs,width(pred));
                neg=bit(f,4,pred<0 ? 1 : pred>0 ? 2 : 0,v<0);
            } else neg=exchange(v<0,.5);
            a[t]=neg ? -mag : mag;
            --left; gap=0; mass+=mag;
        }
        require(!left,"missing nonzero coefficients");

        int vl=hasL ? project(l,a,q,0,1,true) : prev;
        int vu=hasU ? project(u,a,q,0,8,true) : prev;
        int ref=hasL && hasU ? (vl+vu)/2 : hasL ? vl : vu;
        Stats dc{ch,0,0,Key(scale(total)),Key(width(mass)),Key(width(q[0])),
                 Key(width(vl-vu)),Key(width(l[0]-u[0])),Key(width(ref)),
                 Key(sym(vl-vu)+1),Key(width(vl-prev)),Key(width(vu-prev))};
        // Invertible V4.0 distance order on the signed DC range.
        int label=source_ ? 0 : dx::rank(truth[0]+2047,ref+2047,4095);
        int r=positive(dc,5,label+1,12)-1;
        a[0]=int(dx::unrank(r,ref+2047,4095))-2047;
        require(source_ || truth==a,"encoder state mismatch");
        plane.blocks[i]=a;
    }
public:
    explicit Model(wire::Reader* source=nullptr) : source_(source) {}
    void run(jpeg::Frame& frame, bool spatial) {
        frame.traverse([](int){},[&](int c,int i,int x,int y,int prev) {
            block(frame,c,i,x,y,prev,spatial);
        });
    }
    Bytes finish() { return sink_.finish(); }
};
}  // namespace trial
