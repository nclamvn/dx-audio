// SPDX-License-Identifier: LGPL-3.0-or-later
// The reference predictor retains the original update order and feature slots.
#pragma once

#include "symbol.hpp"
#include <unordered_map>
#include <vector>

namespace dx {
enum class Order { natural, distance };
struct Probabilities {
    double logistic, hierarchical;
};
struct Prediction {
    Key value;
    double logistic_bits, hierarchical_bits;
};

namespace detail {
inline Key hash32(Key v) {
    v ^= v >> 16;
    v *= 0x7feb352dU;
    v ^= v >> 15;
    v *= 0x846ca68bU;
    return v ^ (v >> 16);
}
inline Key join(Key a, Key b) { return a * 0x9e3779b1U + b; }

struct Counter {
    Key tag = 0;
    std::uint16_t a = 0, b = 0;
    void learn(bool bit) {
        if (bit) ++b;
        else ++a;
        if (a+b > 1023) {
            a = (a+1) >> 1;
            b = (b+1) >> 1;
        }
    }
};

struct Weight {
    float v[feature_count]{}, bias = 0, steps = 0;
    void train(double error, const float* x, double norm, double factor) {
        ++steps;
        double rate = factor / (1 + std::sqrt(steps/15000.));
        float delta = float(error * rate / (30 + .10*norm));
        bias += delta;
        for (int i = 0; i < feature_count; ++i) v[i] += x[i]*delta;
    }
};

struct Path {
    Key node = 1, lo = 0, hi, depth = 0;
    explicit Path(Key n) : hi(n) {}
    Key split(Order order) const {
        if (order == Order::distance && depth < 5 && lo == (1U << depth)-1) {
            Key p = (1U << (depth+1))-1;
            if (p < hi) return p;
        }
        return (lo+hi)/2;
    }
    void take(bool bit, Key pivot) {
        if (bit) lo = pivot;
        else hi = pivot;
        node = node*2 + bit;
        ++depth;
    }
};
}  // namespace detail

// Stateful and file-local. The caller supplies a bit only after the two
// probabilities have been computed. A decoder can use the same traversal.
class Predictor {
    static constexpr Key size = 1U << 21;
    Order order_;
    std::vector<detail::Counter> table_{size};
    // Independent namespaces avoid overlap for sparse or large field identifiers.
    struct Field {
        detail::Weight global;
        detail::Weight depth[16];
    };
    std::unordered_map<Key, Field> fields_;
    std::vector<detail::Weight> conditions_{15744};
    float ln_[1025]{};

    template<class Reveal>
    bool step(const Context& ctx, Field& field, const detail::Path& path,
              Key pivot, Reveal& reveal, double& q0, double& q1) {
        using detail::join;
        using detail::hash32;
        Key base = join(join(ctx.field, ctx.alphabet), path.node);
        float logits[feature_count];
        detail::Counter* cells[feature_count];
        double norm = 0, back = .5;
        for (int j = 0; j < feature_count; ++j) {
            Key key = hash32(join(join(base,j),ctx.keys[j]));
            auto& z = table_[key & (size-1)];
            if (z.tag != key) z = {key,0,0};
            cells[j] = &z;
            logits[j] = ln_[z.b] - ln_[z.a];
            norm += logits[j]*logits[j];
            if (j==0 || j==1 || j==2 || j==10 || j==18 || j==27 || j==31) {
                double strength = j == 0 ? 1 : 10;
                back = (z.b + strength*back) / (z.a + z.b + strength);
            }
        }
        auto& a = field.global;
        auto& b = field.depth[std::min(path.depth,15U)];
        auto& c = conditions_[hash32(join(join(ctx.field,ctx.channel),ctx.condition)) % conditions_.size()];
        double logit = a.bias+b.bias+c.bias+.50*logits[0]+.20*logits[1];
        for (int j = 0; j < feature_count; ++j)
            logit += logits[j]*(a.v[j]+b.v[j]+c.v[j]);
        double pred = 1 / (1 + std::exp(-std::clamp(logit,-16.,16.)));
        require(pred > 0 && pred < 1 && back > 0 && back < 1, "invalid probability");
        bool bit = reveal(Probabilities{pred,back}, pivot);
        q0 *= bit ? pred : 1-pred;
        q1 *= bit ? back : 1-back;
        double err = bit-pred;
        a.train(err,logits,norm,.16);
        b.train(err,logits,norm,.18);
        c.train(err,logits,norm,.11);
        for (auto* z : cells) z->learn(bit);
        return bit;
    }

public:
    explicit Predictor(Order order) : order_(order) {
        for (int i = 0; i < 1025; ++i) ln_[i] = float(std::log(i+.35));
    }

    template<class Reveal>
    Prediction walk(const Context& ctx, Reveal&& reveal) {
        check_alphabet(ctx.alphabet, ctx.reference);
        auto& field = fields_[ctx.field];
        detail::Path path(ctx.alphabet);
        double q0 = 1, q1 = 1;
        while (path.hi - path.lo > 1) {
            auto pivot = path.split(order_);
            bool bit = step(ctx,field,path,pivot,reveal,q0,q1);
            path.take(bit,pivot);
        }
        require(q0 > 0 && q1 > 0, "likelihood underflow");
        Key value = order_ == Order::distance ? unrank(path.lo,ctx.reference,ctx.alphabet) : path.lo;
        return {value,-std::log2(q0),-std::log2(q1)};
    }

    Prediction observe(const Context& ctx, Key value) {
        require(value < ctx.alphabet, "value outside alphabet");
        Key label = order_ == Order::distance ? rank(value,ctx.reference,ctx.alphabet) : value;
        return walk(ctx, [label](Probabilities, Key pivot) { return label >= pivot; });
    }
};
}  // namespace dx
