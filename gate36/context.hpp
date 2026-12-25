// V3.6 offline probes. Only the decoded prefix may inform these features.
#pragma once
#include <algorithm>
#include <array>
#include <cstdint>
#include <vector>
#include <cmath>
#include <stdexcept>
#include <string>
namespace side {
using namespace std;
inline void need(bool ok,const char *msg){if(!ok)throw runtime_error(msg);}
struct Word {
    double bits;
    uint16_t id,y,n,ch,v[8];
};
static_assert(sizeof(Word)==32);
using U=uint32_t;
inline U hash32(U v){
    v^=v>>16;v*=0x7feb352dU;v^=v>>15;v*=0x846ca68bU;return v^(v>>16);
}
inline U join(U a,U b){return a*0x9e3779b1U+b;}
inline int lg(unsigned x){return x?32-__builtin_clz(x):0;}
inline int diff(int x,int y){
    int d=x-y;
    return d==0?0:d>0?2*lg(d):2*lg(-d)-1;
}
// Index in order of increasing distance to a known reference, lower wins ties.
inline int rank_of(int y,int r,int n){
    int d=abs(y-r);
    return d?1+min(d-1,r)+min(d-1,n-1-r)+(y>r&&d<=r):0;
}
struct History {
    int last=0,before=0,run=0;
    U seq=0;
    void add(int y){
        run=last==y?min(65535,run+1):1;
        seq=(seq<<8)|U(y&255);
        before=last;last=y;
    }
};
constexpr int K=32;
struct Context {
    array<U,K> keys{};
    int ref=0,condition=0;
    U where=0,match=0;
};
struct Mark {U tag=0;int value=-1;};
struct Features {
    History hist[33][16]{};
    vector<Mark> memory=vector<Mark>(1<<18);
    // Aligned history is written only after observing a matching first channel.
    vector<Mark> left=vector<Mark>(1<<19);
    int last_len[16][578]{},prev_len[16]{},last_mag[16][578]{};
    static U address(const Word& w){
        const auto *v=w.v;
        int id=w.id,slot=-1;
        if(id==6||id==7)slot=v[2];
        if(id==9)slot=v[3];
        if(id==10||id==11)slot=v[5];
        if(id>=12&&id<=23)slot=v[6];
        if(slot<0)return 0;
        int sub=id==20?v[0]:id==21?v[0]+16*v[7]:id==19?v[7]:0;
        return 1+((U(id)*65536+U(slot))*64+U(sub));
    }
    Context before(const Word& w)const{
        const auto *v=w.v;
        int id=w.id,c=w.ch,n=w.n;
        const auto& q=hist[id][c];
        int h=q.last,t=q.before;
        Context o;
        o.where=address(w);
        const Mark& l=left[hash32(o.where)&(left.size()-1)];
        int other=(o.where&&(c&1)&&l.tag==o.where)?l.value:512;
        o.match=hash32(join(id*16+c,q.seq));
        const Mark& m=memory[o.match&(memory.size()-1)];
        int next=m.tag==o.match && m.value>=0?m.value:512;
        int a=v[0],b=v[1],d=v[2],e=v[3],f=v[4],g=v[5],z=v[6],j=v[7],ref=h;
        if(id==6){ref=0;d=diff(a,140);e=a/4;f=h>127?256-h:h;}
        if(id==7){d=a/4;e=a/8;f=diff(a,140);ref=other<512?other:h;}
        if(id==9){e=a/4;f=a/8;g=diff(a,140);ref=other<512?other:h;}
        if(id==10||id==11){g=v[6];z=e/8;ref=other<512?other:h;}
        if((id>=12 && id<=19)||id==22||id==23){
            z=e/8;
            if(id>=12 && id<=14)ref=id==12?h:(id==14?j%32:j);
            if(id==22||id==23){ref=max(h,e/2);g=diff(h,e/2);f=e/2;}
        }
        if(id==20||id==21){
            // Position, previous band, previous line, gain, length class, count, group, block features.
            z=a/3;g/=16;ref=b;
        }
        if(id==24){
            need(a<578,"extension position");
            int last=last_len[c][a];
            z=prev_len[c];j=lg(15+v[7]);
            f=diff(last,z);ref=(last+z+1)/2;
        }
        if(id==25){
            need(a<578&&e<=12&&d<=13,"tail");
            int past=last_mag[c][a];
            z=(past>>e)&1;
            j=diff(lg(past),d);
            ref=z;f=min(f,15);
        }
        if(id==32){
            need(a<578&&d<13,"cross position");
            int pred=clamp(int(((15LL+f)*g+128)/256)-15,0,(1<<min(b,13))-1);
            ref=(pred>>d)&1;f=diff(pred>>(d+1),e>>(d+1));g=lg(pred);
        }
        if(id==26){a%=64;b%=32;e=lg(e);f=d&15;g=b&7;}
        if(id==27||id==28){a=lg(a);f=b&3;g=q.seq&255;z=lg(q.run);}
        o.ref=clamp(ref,0,n-1);
        int r=lg(q.run),cls=id==20||id==21?b:id>=24?min(15,a/4):min(31,a/8);
        o.condition=cls;
        o.keys={0U,U(c),U(h),join(h,t),q.seq&0xffffffU,q.seq,
                join(h,r),U(other),U(next),U(a),U(b),U(d),U(e),U(f),U(g),U(z),U(j),
                join(a,b),join(b,d),join(a,d),join(e,f),join(z,j),join(c,h),
                join(c,cls),join(c,d),join(other,h),join(next,h),join(d,e),
                join(a/4,b),join(b,z),join(cls,ref),join(c,join(a,b))};
        if(id==20||id==21){
            o.keys[19]=join(z,d);o.keys[20]=join(e/4,b);
            o.keys[21]=join(a,other);o.keys[24]=join(a,f);
            o.keys[26]=join(h,join(b,d));o.keys[27]=join(diff(b,d),z);
            o.keys[28]=join(z,b);o.keys[29]=join(other,b);
            o.keys[30]=join(c,join(a,d));o.keys[31]=join(a,join(b,d));
        }else if(id==24||id==25||id==32){
            o.keys[2]=U(a/4);o.keys[3]=join(a/8,b);
            o.keys[4]=join(d,z);o.keys[5]=join(f,g);
            o.keys[7]=join(b,e);o.keys[8]=join(a/8,z);
            o.keys[17]=join(a/4,d);o.keys[19]=join(b,f);
            o.keys[22]=join(c,b);o.keys[25]=join(f,z);
            o.keys[26]=join(g,j);o.keys[28]=join(b,join(d,e));
            o.keys[30]=join(cls,d);o.keys[31]=join(c,join(b,d));
        }else if(id>=9&&id<=23){
            o.keys[4]=join(a/4,d);o.keys[5]=join(a/8,b);
            o.keys[6]=join(d,z);o.keys[17]=join(z,b);o.keys[19]=join(z,h);
            o.keys[24]=join(j,z);o.keys[26]=join(j,h);o.keys[28]=join(a/4,z);
            o.keys[31]=join(c,join(z,d));
        }
        return o;
    }
    void learn(const Word& w,const Context& o){
        int c=w.ch,y=w.y;
        const auto *v=w.v;
        if(o.where&&!(c&1))left[hash32(o.where)&(left.size()-1)]={o.where,y};
        memory[o.match&(memory.size()-1)]={o.match,y};
        hist[w.id][c].add(y);
        if(w.id==24){
            last_len[c][v[0]]=prev_len[c]=y;
            if(y<2)last_mag[c][v[0]]=y;
        }else if(w.id==25 && v[3]==0)last_mag[c][v[0]]=2*v[4]+y;
    }
};
}
