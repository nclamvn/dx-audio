// SPDX-License-Identifier: LGPL-3.0-or-later
// Frozen trace reader. Only this adapter knows the previous data layout.
#include <dx/estimator.hpp>
#include "../gate36/context.hpp"
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>

namespace {
void feed(dx::Estimator& engine, side::Features& history, const side::Word& w) {
    dx::require(w.id >= 1 && w.id <= 32 && w.n >= 2 && w.n <= 289 &&
                w.ch < 16 && w.y < w.n, "invalid trace fields");
    auto masked = w;
    masked.y = 65535;
    masked.bits = std::numeric_limits<double>::quiet_NaN();
    auto x = history.before(masked);
    dx::Context ctx{w.id,w.n,w.ch,dx::Key(x.ref),dx::Key(x.condition),x.keys};
    engine.observe(ctx,{w.y,w.bits});
    history.learn(w,x);
}
}

int main(int argc, char** argv) try {
    dx::require(argc == 2, "usage: replay INPUT.trace");
    std::uint16_t one = 1;
    dx::require(*reinterpret_cast<unsigned char*>(&one) == 1, "little endian required");
    std::ifstream in(argv[1],std::ios::binary | std::ios::ate);
    std::streamoff size = in.tellg();
    dx::require(size > 0 && size % sizeof(side::Word) == 0, "invalid trace length");
    in.seekg(0);
    auto history = std::make_unique<side::Features>();
    dx::Estimator engine(dx::Mode::audit);
    side::Word word{};
    while (size > 0) {
        dx::require(bool(in.read(reinterpret_cast<char*>(&word),sizeof(word))), "short read");
        feed(engine,*history,word);
        size -= sizeof(word);
    }
    auto rows = engine.results();
    std::cout << "field,symbols,contexts,bits,causal,grid,lower,upper,raw_mix,raw_back,rank_mix,rank_back\n"
              << std::setprecision(17);
    for (int j = 1; j <= 32; ++j) {
        auto& z = rows[j];
        const auto b = z.retrospective.value_or(dx::Bounds{});
        std::cout << j << ',' << z.symbols << ',' << z.contexts << ',' << z.bits
                  << ',' << z.causal << ',' << z.grid << ',' << b.lower << ',' << b.upper;
        for (double value : z.individual) std::cout << ',' << value;
        std::cout << '\n';
    }
    return 0;
} catch (const std::exception& e) {
    std::cerr << e.what() << '\n';
    return 1;
}
