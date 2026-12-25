// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once
#include "../gate41/jpeg.hpp"

namespace trial {
using wire::Bytes;

// Byte renormalization. At least two code points are available before
// every step. A singleton interval emits all four bytes before reuse.
struct Range {
    uint32_t lo=0, hi=~0U;
    uint32_t split(float p) const {
        uint32_t q=std::clamp(uint32_t(65536.f*p+0.5f),1U,65535U);
        return lo+uint32_t((uint64_t(hi-lo)*q)>>16);
    }
    void shift() { lo<<=8; hi=(hi<<8)|255; }
};
struct Source : Range {
    const Bytes& data;
    size_t pos=0;
    uint32_t code=0;
    explicit Source(const Bytes& bytes): data(bytes) {
        for (int i=0;i<4;++i) pull();
    }
    void pull() {
        dx::require(pos<data.size(),"truncated range stream");
        code=(code<<8)|data[pos++];
    }
    bool read(float p) {
        uint32_t pivot=split(p);
        bool bit=code<=pivot;
        if (bit) hi=pivot;
        else lo=pivot+1;
        while ((lo^hi)<(1U<<24)) { shift(); pull(); }
        return bit;
    }
};
struct Sink : Range {
    Bytes data;
    void write(bool bit,float p) {
        uint32_t pivot=split(p);
        if (bit) hi=pivot;
        else lo=pivot+1;
        while ((lo^hi)<(1U<<24)) { data.push_back(lo>>24); shift(); }
    }
    Bytes finish() {
        for (int i=0;i<4;++i) { data.push_back(lo>>24); lo<<=8; }
        return std::move(data);
    }
};
}  // namespace trial
