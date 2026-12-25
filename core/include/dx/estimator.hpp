// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include "predictor.hpp"
#include <limits>
#include <map>
#include <optional>
#include <tuple>

namespace dx {
enum class Mode { online, audit };
struct Bounds { double lower = 0, upper = 0; };
struct Result {
    std::uint64_t symbols = 0, contexts = 0;
    double bits = 0, causal = 0, grid = 0;
    std::array<double,4> individual{};
    std::optional<Bounds> retrospective;
};

namespace detail {
using Ratios = std::array<double,5>;
using Scores = std::array<double,31>;

// Prior uniform over baseline, 24 partial replacements and 6 pairs.
inline Scores alternatives(const Ratios& r) {
    Scores z{};
    int k = 0;
    z[k++] = 1;
    for (int i = 1; i < 5; ++i)
        for (double w : {1./64,.25,.50,.75,.9375,1.}) z[k++] = (1-w)+w*r[i];
    for (int i = 1; i < 5; ++i)
        for (int j = 1; j < i; ++j) z[k++] = .5*(r[i]+r[j]);
    return z;
}
template<std::size_t N>
inline double mean_gain(const std::array<double,N>& x) {
    double m = *std::max_element(x.begin(),x.end()), s = 0;
    for (double v : x) s += std::exp2(v-m);
    return m + std::log2(s/N);
}

class Bank {
    Scores logw_{};
    std::vector<Ratios> seq_;
    std::uint64_t count_ = 0;

    // Retrospective bounds for this fixed expert family only. This routine
    // never updates the predictors or the posterior used for causal gain.
    Bounds fit(double best) const {
        Ratios q{};
        q.fill(1./5);
        double lower = best, upper = std::numeric_limits<double>::infinity(), n = seq_.size();
        for (int round = 0; round < 64; ++round) {
            Ratios g{};
            double ll = 0;
            for (const auto& r : seq_) {
                double a = 0;
                for (int j = 0; j < 5; ++j) a += q[j]*r[j];
                ll += std::log2(a);
                for (int j = 0; j < 5; ++j) g[j] += r[j]/a;
            }
            double price = n*std::log2(*std::max_element(g.begin(),g.end())/n);
            lower = std::max(lower,ll);
            upper = std::min(upper,ll+std::max(0.,price));
            if (upper-lower < .02) break;
            double total = 0;
            for (int j = 0; j < 5; ++j) {
                q[j] = std::max(1e-12,q[j]*g[j]/n);
                total += q[j];
            }
            for (auto& v : q) v /= total;
        }
        require(std::isfinite(upper) && lower <= upper+.002, "invalid retrospective bounds");
        return {lower,upper};
    }

public:
    void add(const Ratios& r, Mode mode) {
        for (double v : r) require(v > 0 && std::isfinite(v), "invalid likelihood ratio");
        auto p = alternatives(r);
        for (std::size_t j = 1; j < p.size(); ++j) logw_[j] += std::log2(p[j]);
        if (mode == Mode::audit) seq_.push_back(r);
        ++count_;
    }
    void accumulate(Result& z) const {
        ++z.contexts;
        z.symbols += count_;
        double best = *std::max_element(logw_.begin(),logw_.end());
        z.grid += best;
        z.causal += mean_gain(logw_);
        for (int i = 0; i < 4; ++i) {
            std::array<double,7> w{};
            std::copy_n(logw_.begin()+1+6*i,6,w.begin()+1);
            z.individual[i] += mean_gain(w);
        }
        if (!seq_.empty()) {
            if (!z.retrospective) z.retrospective.emplace();
            auto b = fit(best);
            z.retrospective->lower += b.lower;
            z.retrospective->upper += b.upper;
        }
    }
};

inline int size_class(Key alphabet) {
    int i = 0;
    for (Key n = alphabet-1; n > 1 && i < 4; n >>= 1) ++i;
    return i;
}
}  // namespace detail

class Estimator {
    Mode mode_;
    Predictor raw_{Order::natural}, ranked_{Order::distance};
    std::map<std::tuple<Key,Key,int>,detail::Bank> banks_;
    std::map<Key,double> bits_;

public:
    explicit Estimator(Mode mode = Mode::online) : mode_(mode) {}
    void observe(const Context& ctx, Observation y) {
        check_alphabet(ctx.alphabet,ctx.reference);
        require(y.value < ctx.alphabet, "invalid observation");
        double b = y.baseline_bits;
        require(std::isfinite(b) && b >= 0 && b < 512, "invalid baseline");
        auto p = raw_.observe(ctx,y.value);
        auto q = ranked_.observe(ctx,y.value);
        auto& bank = banks_[{ctx.field,ctx.channel,detail::size_class(ctx.alphabet)}];
        bank.add({1.,std::exp2(b-p.logistic_bits),std::exp2(b-p.hierarchical_bits),
                    std::exp2(b-q.logistic_bits),std::exp2(b-q.hierarchical_bits)},mode_);
        bits_[ctx.field] += b;
    }
    std::map<Key,Result> results() const {
        std::map<Key,Result> result;
        for (auto& entry : bits_) result[entry.first].bits = entry.second;
        for (auto& entry : banks_) entry.second.accumulate(result[std::get<0>(entry.first)]);
        return result;
    }
};
}  // namespace dx
