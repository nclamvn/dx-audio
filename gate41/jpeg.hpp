// SPDX-License-Identifier: LGPL-3.0-or-later
// Minimal SOF0 reader and rewriter for trusted benchmark input.
#pragma once
#include "../core/tests/reference.hpp"
#include <array>
#include <cstdlib>

namespace jpeg {
using dx::require;
using wire::Bytes;
using Block = std::array<int,64>;
constexpr int zig[64] = {
     0, 1, 8,16, 9, 2, 3,10,17,24,32,25,18,11, 4, 5,
    12,19,26,33,40,48,41,34,27,20,13, 6, 7,14,21,28,
    35,42,49,56,57,50,43,36,29,22,15,23,30,37,44,51,
    58,59,52,45,38,31,39,46,53,60,61,54,47,55,62,63
};
inline int width(int v) {
    unsigned x = std::abs(v);
    return x ? 32-__builtin_clz(x) : 0;
}

struct Input {
    const Bytes& b;
    size_t pos = 0;
    int byte() {
        require(pos < b.size(),"truncated JPEG");
        return b[pos++];
    }
    int u16() {
        int a = byte();
        return a*256 + byte();
    }
    int pending = 0, val = 0;
    int bit() {
        if (!pending) {
            val = byte();
            if (val == 255) require(byte()==0,"bad entropy stuffing");
            pending = 8;
        }
        return (val >> --pending)&1;
    }
    int magnitude(int n) {
        if (!n) return 0;
        int x = 0;
        for (int i = 0; i < n; ++i) x = x*2+bit();
        return x >= (1<<(n-1)) ? x : x+1-(1<<n);
    }
    int align() {
        const int pad = val & ((1<<pending)-1);
        pending = 0;
        return pad;
    }
};

struct Output {
    Bytes& b;
    int val = 0, used = 0;
    void put(int v, int n) {
        for (int j=n-1; j>=0; --j) {
            val = val*2 + ((v>>j)&1);
            if (++used == 8) {
                b.push_back(val);
                if (val == 255) b.push_back(0);
                val = used = 0;
            }
        }
    }
    void mag(int v) {
        int n = width(v);
        put(v < 0 ? v-1+(1<<n) : v,n);
    }
    void align(int pad) {
        int n = (8-used)&7;
        require(pad < (1<<n),"bad alignment bits");
        put(pad,n);
    }
};

struct Huff {
    int count[17]{}, start[17]{}, base[17]{};
    int values[256]{}, codes[256]{}, lengths[256]{};
    bool defined = false;

    void read(Input& in) {
        *this = Huff{};
        int code = 0, total = 0;
        for (int i = 1; i <= 16; ++i) {
            start[i] = code;
            base[i] = total;
            total += count[i] = in.byte();
            code += count[i];
            require(code < (1<<i) && total <= 256,"oversubscribed table");
            code *= 2;
        }
        require(total != 0,"empty table");
        for (int i = 1; i <= 16; ++i) for (int j = 0; j < count[i]; ++j) {
            int v = in.byte();
            require(!lengths[v],"duplicate Huffman symbol");
            values[base[i]+j] = v;
            lengths[v] = i;
            codes[v] = start[i]+j;
        }
        defined = true;
    }
    int decode(Input& in) const {
        int x = 0;
        for (int i = 1; i <= 16; ++i) {
            x = 2*x+in.bit();
            if (x >= start[i] && x < start[i]+count[i]) return values[base[i]+x-start[i]];
        }
        throw std::invalid_argument("bad Huffman code");
    }
    void emit(Output& out, int v) const {
        require(v >= 0 && v < 256 && lengths[v],"symbol absent from original table");
        out.put(codes[v],lengths[v]);
    }
};

struct Plane {
    int id=0, h=0, v=0, tq=0, dc=0, ac=0, stride=0;
    std::vector<Block> blocks;
};

struct Frame {
    std::array<Plane,3> planes;
    int nc=0, order[3]{}, cols=0, rows=0, restart=0;
    Block quant[4]{};
    Huff tables[2][4];
    Bytes padding;
    size_t prefix=0, end=0;

    void header(Input& in) {
        require(in.u16() == 0xffd8,"SOI");
        bool scan = false;
        while (!scan) {
            require(in.byte()==255,"bad marker");
            int m = in.byte();
            while (m==255) m = in.byte();
            int length = in.u16();
            require(length >= 2 && in.pos+length-2 <= in.b.size(),"segment length");
            size_t stop = in.pos+length-2;
            if (m==0xc0) {
                require(!nc && in.byte()==8,"expected 8-bit SOF0");
                int y=in.u16(), x=in.u16();
                nc = in.byte();
                require((nc==1 || nc==3) && x>0 && y>0,"component count or size");
                int mh=1, mv=1, blocks=0;
                for (int j=0; j<nc; ++j) {
                    Plane& p=planes[j];
                    p.id = in.byte();
                    for (int i=0; i<j; ++i) require(p.id!=planes[i].id,"duplicate id");
                    int hv=in.byte();
                    p.h=hv>>4; p.v=hv&15; p.tq=in.byte();
                    require(p.h>=1 && p.h<=4 && p.v>=1 && p.v<=4 && p.tq<4,"sampling");
                    require(nc!=1 || hv==17,"grayscale sampling");
                    mh=std::max(mh,p.h); mv=std::max(mv,p.v);
                    blocks += p.h*p.v;
                }
                cols=(x+8*mh-1)/(8*mh); rows=(y+8*mv-1)/(8*mv);
                require(blocks<=10 && 1LL*blocks*cols*rows<=500000,"frame limit");
            } else if (m==0xc4) {
                while (in.pos<stop) {
                    int t=in.byte();
                    require((t&0xec)==0,"Huffman index");
                    tables[t>>4][t&15].read(in);
                }
            } else if (m==0xdb) {
                while (in.pos<stop) {
                    int t=in.byte();
                    require(t<4,"8-bit quantizer required");
                    for (int k : zig) {
                        int q=in.byte();
                        require(q>0,"zero quantizer");
                        quant[t][k]=q;
                    }
                }
            } else if (m==0xdd) {
                restart=in.u16();
            } else if (m==0xda) {
                require(nc && in.byte()==nc,"single interleaved scan required");
                bool seen[3]{};
                for (int j=0; j<nc; ++j) {
                    int id=in.byte(), t=in.byte(), c=0;
                    while (c<nc && planes[c].id!=id) ++c;
                    require(c<nc && !seen[c] && (t&0xcc)==0,"scan selector");
                    seen[c]=true; order[j]=c;
                    auto& p=planes[c];
                    p.dc=t>>4; p.ac=t&15;
                    require(tables[0][p.dc].defined && tables[1][p.ac].defined && quant[p.tq][0],
                            "missing table");
                    p.stride=cols*p.h;
                    p.blocks.resize(p.stride*rows*p.v);
                }
                require(in.byte()==0 && in.byte()==63 && in.byte()==0,"sequential scan required");
                scan=true;
            } else if ((m>=0xe0 && m<=0xef) || m==0xfe) in.pos=stop;
            else throw std::invalid_argument("unsupported JPEG marker");
            require(in.pos==stop,"wrong segment length");
        }
        prefix=in.pos;
    }

    template<class Begin, class Visit>
    void traverse(Begin begin, Visit visit) {
        int prev[3]{};
        for (int m=0; m<rows*cols; ++m) {
            if (restart && m && m%restart==0) {
                begin((m/restart-1)&7);
                std::fill_n(prev,3,0);
            }
            for (int j=0; j<nc; ++j) {
                int c=order[j];
                auto& p=planes[c];
                for (int y=0; y<p.v; ++y) for (int x=0; x<p.h; ++x) {
                    int bx=(m%cols)*p.h+x, by=(m/cols)*p.v+y;
                    int i=by*p.stride+bx;
                    visit(c,i,bx,by,prev[c]);
                    prev[c]=p.blocks[i][0];
                }
            }
        }
    }

    void parse(const Bytes& src) {
        Input in{src};
        header(in);
        traverse([&](int i) {
            padding.push_back(in.align());
            require(in.u16()==0xffd0+i,"restart marker");
        },[&](int c,int i,int,int,int prev) {
            auto& p=planes[c];
            auto& a=p.blocks[i];
            int n=tables[0][p.dc].decode(in);
            require(n<=11,"DC category");
            a[0]=prev+in.magnitude(n);
            require(std::abs(a[0])<=2047,"DC range");
            for (int k=1; k<64;) {
                int s=tables[1][p.ac].decode(in);
                if (!s) break;
                if (s==240) {
                    k+=16;
                    require(k<=64,"ZRL overflow");
                    continue;
                }
                k+=s>>4;
                n=s&15;
                require(n && n<=10 && k<64,"AC run");
                a[zig[k++]]=in.magnitude(n);
            }
        });
        padding.push_back(in.align());
        end=in.pos;
        require(in.u16()==0xffd9,"expected EOI");
    }

    void render(Bytes& b) {
        Output out{b};
        size_t pad=0;
        traverse([&](int i) {
            out.align(padding.at(pad++));
            b.push_back(255); b.push_back(0xd0+i);
        },[&](int c,int i,int,int,int prev) {
            auto& p=planes[c];
            auto& a=p.blocks[i];
            int d=a[0]-prev;
            require(width(d)<=11,"DC difference");
            tables[0][p.dc].emit(out,width(d));
            out.mag(d);
            auto& ac=tables[1][p.ac];
            int zeros=0;
            for (int k=1; k<64; ++k) {
                int v=a[zig[k]];
                if (!v) { ++zeros; continue; }
                while (zeros>=16) { ac.emit(out,240); zeros-=16; }
                ac.emit(out,zeros*16+width(v));
                out.mag(v);
                zeros=0;
            }
            if (zeros) ac.emit(out,0);
        });
        out.align(padding.at(pad++));
        require(pad==padding.size(),"padding count");
    }
};
}  // namespace jpeg
