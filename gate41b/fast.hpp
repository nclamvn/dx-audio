// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once
#include <array>
#include <cstdint>
#include <cmath>
#include <immintrin.h>

namespace trial {
struct Fast {
    struct Pair {
        uint8_t count[2]{};
        void learn(unsigned bit) {
            if (++count[bit]==255) {
                count[0]=(count[0]+1)/2;
                count[1]=(count[1]+1)/2;
            }
        }
    };
    struct Weights {
        float w[8]={.13f,.16f,.14f,.14f,.12f,.12f,.1f,.09f};
        float bias=0;
    };
    static constexpr int B=14;
    Pair table[8][1<<B]{};
    Pair shortcounts[8192]{};
    Weights mixers[2048]{};
    float logs[256]{}, sigmoid[4097]{};

    Fast() {
        for (int j=0;j<256;++j) logs[j]=std::log(j+.4);
        for (int j=0;j<=4096;++j) sigmoid[j]=1./(1+std::exp((2048-j)/192.));
    }
    static float sum(__m256 a) {
        auto b=_mm_add_ps(_mm256_castps256_ps128(a),_mm256_extractf128_ps(a,1));
        b=_mm_add_ps(b,_mm_movehl_ps(b,b));
        return _mm_cvtss_f32(_mm_add_ss(b,_mm_shuffle_ps(b,b,0x55)));
    }
    template<class Exchange>
    bool predict(Key kind,Key sub,const Stats& f,Exchange call) {
        Key family=kind*256+sub;
        Key ch=f.ch, k=f.k, band=f.freq, a=f.active, d=f.dens, n=f.near, l=f.level;
        Key g=family*193U+ch, m=family*67U;
        // Signs and low-order magnitude bits have weak biases.
        // A short model avoids the 8-way update on those decisions.
        if(kind==4 || kind==13 || kind==15) {
            Key id = kind==4 ? (k*16+f.sign)*2+f.hint :
                  4096+(((family*5+std::min(band,4U))*2654435761U)>>20);
            auto& cell=shortcounts[id];
            float prior=kind==4 ? 4.f : 5.f;
            float p=(cell.count[1]+prior)/(cell.count[1]+cell.count[0]+2*prior);
            bool bit=call(p);
            cell.learn(bit);
            return bit;
        }
        Key v[8]{};
        if (kind==2) {
            v[0]=g*16+band;
            v[1]=g*64+k;
            v[2]=m*32+d;
            v[3]=g*512+band*32+d;
            v[4]=g*512+band*32+a;
            v[5]=m*512+n*32+d;
            v[6]=m*1024+band*64+l*8+std::min(n,7U);
            v[7]=m*4096+k*64+d*2+ch;
        } else if (kind==3) {
            v[0]=g;
            v[1]=m*16+band;
            v[2]=g*32+a;
            v[3]=m*16+n;
            v[4]=m*16+l;
            v[5]=m*512+band*32+a;
            v[6]=m*256+n*16+l;
            v[7]=m*256+band*16+f.hint;
        } else {
            v[0]=family;
            v[1]=g;
            v[2]=m*16+band;
            v[3]=m*32+d;
            v[4]=m*32+a;
            v[5]=m*32+n;
            v[6]=m*16+l;
            v[7]=m*128+std::min(a,15U)*8+std::min(n,7U);
        }
        unsigned slot=(kind*103+std::min(sub,85U)*5+ch*512)%2048;
        auto& mix=mixers[slot];
        float x[8];
        Pair* cells[8];
        #pragma GCC unroll 8
        for (unsigned j=0;j<8;++j) {
            auto& z=table[j][(v[j]*2654435761U)>>(32-B)];
            cells[j]=&z;
            x[j]=logs[z.count[1]]-logs[z.count[0]];
        }
        auto features=_mm256_loadu_ps(x);
        auto weights=_mm256_loadu_ps(mix.w);
        float s=mix.bias+sum(_mm256_mul_ps(features,weights));
        float p=sigmoid[std::clamp(int(2048.5f+192*s),0,4096)];
        bool bit=call(p);
        float rate=(bit-p)*(.09f/(22+sum(_mm256_mul_ps(features,features))));
        mix.bias+=rate;
        _mm256_storeu_ps(mix.w,_mm256_add_ps(weights,_mm256_mul_ps(_mm256_set1_ps(rate),features)));
        #pragma GCC unroll 8
        for (unsigned j=0;j<8;++j) cells[j]->learn(bit);
        return bit;
    }
};
}  // namespace trial
