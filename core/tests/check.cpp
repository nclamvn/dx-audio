// SPDX-License-Identifier: LGPL-3.0-or-later
#include <dx/estimator.hpp>
#include <iostream>
#include <numeric>

namespace {
using dx::Key;
using dx::require;

template<class F> void reject(F f) {
    try { f(); }
    catch (const std::invalid_argument&) { return; }
    throw std::runtime_error("invalid input accepted");
}

std::uint64_t ranks() {
    std::uint64_t count = 0;
    for (Key n = 2; n <= 289; ++n) {
        std::vector<Key> sorted(n);
        for (Key r = 0; r < n; ++r) {
            std::iota(sorted.begin(),sorted.end(),0U);
            std::stable_sort(sorted.begin(),sorted.end(),[r](Key a, Key b) {
                return std::abs(int(a)-int(r)) < std::abs(int(b)-int(r));
            });
            for (Key i = 0; i < n; ++i) {
                require(dx::rank(sorted[i],r,n) == i && dx::unrank(i,r,n) == sorted[i], "bijection");
                ++count;
            }
        }
    }
    for (Key n : {290,512,4095,36000,65535,65536}) {
        for (Key r : {0U,1U,n/2,n-2,n-1}) for (Key v = 0; v < n; ++v) {
            require(dx::unrank(dx::rank(v,r,n),r,n) == v, "large alphabet");
            ++count;
        }
    }
    return count;
}

void probabilities(dx::Order mode) {
    dx::Context ctx{0xffffffffU,17,4444,7,3};
    dx::Predictor previous(mode);
    for (Key i = 0; i < 3000; ++i)
        previous.observe(ctx,i%23 ? 7 : i%17);
    double m = 0, h = 0;
    for (Key v = 0; v < ctx.alphabet; ++v) {
        auto copy = previous;
        auto p = copy.observe(ctx,v);
        require(p.value == v, "incorrect label");
        m += std::exp2(-p.logistic_bits);
        h += std::exp2(-p.hierarchical_bits);
    }
    require(std::abs(m-1) < 1e-12 && std::abs(h-1) < 1e-12, "probability mass");
    dx::Predictor fresh(mode);
    bool first = true;
    auto label = mode == dx::Order::distance ? 0U : 7U;
    auto p = fresh.walk(ctx,[&](dx::Probabilities prob, Key pivot) {
        if (first) require(prob.logistic == .5 && prob.hierarchical == .5, "initial bit probability");
        first = false;
        return label >= pivot;
    });
    require(!first && p.value == 7, "first symbol");
    auto duplicate = dx::Predictor(mode).observe(ctx,7);
    require(p.logistic_bits == duplicate.logistic_bits &&
            p.hierarchical_bits == duplicate.hierarchical_bits, "independent initialization");
    require(previous.observe(ctx,7).logistic_bits < p.logistic_bits, "learning");
}

void mixture() {
    // Independent sequential posterior calculation with 31 uniform priors.
    dx::detail::Bank bank;
    std::array<long double,31> weights{};
    weights.fill(1.L/31);
    long double gain = 0;
    for (int i = 0; i < 200; ++i) {
        dx::detail::Ratios z{1.,i%4 ? .8 : 2.,i%5 ? 1.25 : .11,i%2 ? .68 : 1.4,.97};
        auto grid = dx::detail::alternatives(z);
        for (int j = 0; j < 31; ++j) weights[j] *= grid[j];
        long double s = std::accumulate(weights.begin(),weights.end(),0.L);
        gain += std::log2(s);
        for (auto& w : weights) w /= s;
        bank.add(z,dx::Mode::audit);
        dx::Result partial;
        bank.accumulate(partial);
        require(std::abs(partial.causal-gain) < 1e-9, "causality");
        require(partial.causal <= partial.grid+1.e-8 && partial.grid <= partial.retrospective->lower+1.e-8 &&
                partial.retrospective->lower <= partial.retrospective->upper+1.e-8, "bounds");
    }
}

void validation() {
    double nan = std::numeric_limits<double>::quiet_NaN();
    reject([] { dx::rank(0,0,1); });
    reject([] { dx::rank(0,0,65537); });
    reject([] { dx::rank(2,0,2); });
    reject([] { dx::unrank(2,0,2); });
    reject([] { dx::unrank(0,2,2); });
    reject([] { dx::screen(100,-1); });
    reject([&] { dx::screen(nan,0); });
    require(!dx::screen(10,10).try_encoding && !dx::screen(9,10).try_encoding &&
            dx::screen(11,10).try_encoding, "break-even");
    dx::Estimator engine;
    dx::Context ctx{0,256,0,1,0};
    reject([&] { engine.observe(ctx,{256,8}); });
    reject([&] { engine.observe(ctx,{0,nan}); });
    reject([&] { engine.observe(ctx,{0,512}); });
    reject([&] { engine.observe(ctx,{0,-.1}); });
    require(engine.results().empty(), "mutation on rejection");
    for (auto field : {0U,33U,1000000U,0xffffffffU}) {
        ctx.field = field;
        engine.observe(ctx,{12,8});
        ctx.alphabet = 65536;
        engine.observe(ctx,{65535,16});
        ctx.alphabet = 256;
    }
    auto summary = engine.results();
    require(summary.size()==4, "sparse fields");
    for (const auto& item : summary) require(item.second.bits == 24 && item.second.symbols == 2, "accounting");
}
}  // namespace

int main() {
    auto count = ranks();
    for (auto mode : {dx::Order::natural,dx::Order::distance}) probabilities(mode);
    mixture();
    validation();
    std::cout << "PASS " << count << " rank cases, 4 probability masses, 200 posterior prefixes, "
              << "11 invalid inputs, break-even and sparse identifiers\n";
}
