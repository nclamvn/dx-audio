// SPDX-License-Identifier: LGPL-3.0-or-later
// A tiny test-only binary arithmetic transport. No stable file format.
#pragma once

#include <dx/predictor.hpp>
#include <vector>

namespace wire {
using Word = std::uint32_t;
using Bytes = std::vector<std::uint8_t>;
constexpr Word quarter = 1U << 30, half = 2U * quarter;

struct Interval {
    Word low = 0, high = ~Word{0};

    Word cut(double p1) const {
        const Word count0 = std::clamp<Word>(Word((1-p1)*65536+.5),1,65535);
        std::uint64_t size = std::uint64_t(high)-low+1;
        return low + Word(size*count0 >> 16);
    }

    template<class Renorm>
    void take(bool bit, Word pivot, Renorm renorm) {
        if (bit) low = pivot;
        else high = pivot-1;
        while (true) {
            Word offset;
            if (high < half) offset = 0;
            else if (low >= half) offset = half;
            else if (low >= quarter && high < 3*quarter) offset = quarter;
            else break;
            renorm(offset);
            low = (low-offset)<<1;
            high = ((high-offset)<<1) | 1;
        }
    }
};

class Writer {
    Bytes bytes_;
    std::size_t pending_ = 0;
    unsigned used_ = 0;
    Interval range_;

    void put(bool bit) {
        if (!used_) bytes_.push_back(0);
        bytes_.back() |= unsigned(bit) << (7-used_);
        used_ = (used_+1) % 8;
    }
    void emit(bool bit) {
        put(bit);
        while (pending_) {
            put(!bit);
            --pending_;
        }
    }

public:
    void write(bool bit, double p1) {
        range_.take(bit,range_.cut(p1),[this](Word offset) {
            if (offset == quarter) ++pending_;
            else emit(offset == half);
        });
    }
    Bytes finish() {
        ++pending_;
        emit(range_.low >= quarter);
        bytes_.resize(bytes_.size()+4);  // Explicit decoder lookahead.
        return bytes_;
    }
};

class Reader {
    const Bytes& bytes_;
    std::size_t pos_ = 0;
    Word code_ = 0;
    Interval range_;

    bool get() {
        dx::require(pos_/8 < bytes_.size(), "truncated test stream");
        auto i = pos_++;
        return (bytes_[i/8] >> (7-i%8)) & 1;
    }

public:
    explicit Reader(const Bytes& bytes) : bytes_(bytes) {
        for (int i = 0; i < 32; ++i) code_ = (code_<<1) | get();
    }
    bool read(double p1) {
        auto pivot = range_.cut(p1);
        bool bit = code_ >= pivot;
        range_.take(bit,pivot,[this](Word offset) { code_ = ((code_-offset)<<1) | get(); });
        return bit;
    }
};

inline Word crc(const Bytes& bytes) {
    Word v = ~Word{0};
    for (auto b : bytes) {
        v ^= b;
        for (int i = 0; i < 8; ++i) v = (v>>1) ^ (0xedb88320U * (v & 1U));
    }
    return ~v;
}
inline void put_word(Bytes& dst, Word v) {
    for (int j = 0; j < 4; ++j) dst.push_back((v>>(8*j)) & 255);
}
inline Word read_word(const Bytes& src, int start) {
    Word v = 0;
    for (int j = 0; j < 4; ++j) v |= Word(src.at(start+j))<<(8*j);
    return v;
}
}  // namespace wire
