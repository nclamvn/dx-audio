// SPDX-License-Identifier: LGPL-3.0-or-later
#include <dx/estimator.hpp>
#include "reference.hpp"
#include <iomanip>
#include <iostream>

namespace {
using namespace wire;

// A second adapter. Neither a field ID nor a channel number is restricted
// to the values in the legacy data. Context is solely a decoded prefix.
struct Angle {
    Word last = 0, delta = 0;
    dx::Context before() const {
        dx::Context ctx{100000,256,70,(last+delta)&255,delta/16};
        ctx.keys[1] = delta;
        ctx.keys[2] = last;
        ctx.keys[10] = delta/4;
        ctx.keys[18] = last/8;
        ctx.keys[27] = (delta<<8) | last;
        ctx.keys[31] = ctx.reference;
        return ctx;
    }
    void learn(Word v) {
        delta = (v-last)&255;
        last = v;
    }
};

Bytes source(bool noise) {
    Bytes b;
    Word seed = 1;
    for (Word i = 0; i < 16384; ++i) {
        seed ^= seed<<13;
        seed ^= seed>>17;
        seed ^= seed<<5;
        b.push_back((noise ? seed : 3*i) & 255);
    }
    return b;
}

dx::Result estimate(const Bytes& src, dx::Mode mode) {
    Angle history;
    dx::Estimator engine(mode);
    for (auto b : src) {
        engine.observe(history.before(),{b,8});
        history.learn(b);
    }
    return engine.results().at(100000);
}

Bytes encode(const Bytes& src) {
    Angle history;
    Writer writer;
    dx::Predictor model(dx::Order::distance);
    for (auto v : src) {
        auto ctx = history.before();
        auto label = dx::rank(v,ctx.reference,ctx.alphabet);
        auto pred = model.walk(ctx,[&](dx::Probabilities p, dx::Key pivot) {
            bool bit = label >= pivot;
            writer.write(bit,p.logistic);
            return bit;
        });
        dx::require(pred.value == v, "encoder path");
        history.learn(v);
    }
    auto payload = writer.finish();
    Bytes packet{'D','X','T','0'};
    put_word(packet,src.size());
    put_word(packet,crc(src));
    put_word(packet,crc(payload));
    packet.insert(packet.end(),payload.begin(),payload.end());
    return packet;
}

// Has no access to the generator, original bytes, estimates or encoder state.
Bytes decode(const Bytes& packet) {
    dx::require(packet.size() >= 20 && read_word(packet,0)==0x30545844, "test header");
    auto n = read_word(packet,4);
    dx::require(n <= 16384, "test size");
    Bytes payload(packet.begin()+16,packet.end());
    dx::require(crc(payload) == read_word(packet,12), "payload CRC");
    Bytes result;
    Reader reader(payload);
    dx::Predictor model(dx::Order::distance);
    Angle history;
    for (Word i = 0; i < n; ++i) {
        auto pred = model.walk(history.before(),[&](dx::Probabilities p, dx::Key) {
            return reader.read(p.logistic);
        });
        result.push_back(pred.value);
        history.learn(pred.value);
    }
    dx::require(crc(result) == read_word(packet,8), "source CRC");
    return result;
}

void reject(const Bytes& packet) {
    try { decode(packet); }
    catch (const std::invalid_argument&) { return; }
    throw std::runtime_error("accepted damage");
}

void test(bool noise) {
    auto src = source(noise);
    auto a = estimate(src,dx::Mode::online);
    auto b = estimate(src,dx::Mode::audit);
    dx::require(a.symbols == src.size() && a.bits == src.size()*8 &&
                a.causal == b.causal && a.individual == b.individual && a.grid == b.grid &&
                !a.retrospective && b.retrospective, "modes");
    auto d = dx::screen(a.causal,128);
    dx::require(d.try_encoding == !noise, "screen");
    // Force both candidates for diagnostics, even when the screen declines.
    // This one predictor is distinct from the estimator's mixture.
    auto packet = encode(src);
    dx::require(decode(packet) == src, "byte mismatch");
    dx::require((packet.size() < src.size()) == !noise, "physical decision");
    auto bad = packet;
    bad.back() ^= 1;
    reject(bad);
    bad = packet;
    bad.pop_back();
    reject(bad);
    bad = packet;
    bad[8] ^= 1;
    reject(bad);
    std::cout << (noise ? "xorshift32" : "cycle") << ',' << src.size() << ','
              << std::setprecision(17) << a.causal << ',' << d.net_bits << ','
              << (d.try_encoding ? "try" : "keep") << ',' << packet.size() << ','
              << std::min(packet.size(),src.size()) << ",0,3\n";
}
}  // namespace

int main() {
    std::cout << "sample,input_bytes,causal_gain_bits,estimated_net_bits,screen,"
                 "trial_bytes,chosen_bytes,wrong_bytes,rejected_damage\n";
    test(false);
    test(true);
}
