// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <stdexcept>

namespace dx {
using Key = std::uint32_t;
inline constexpr int feature_count = 32;

// Only information available before decoding this symbol belongs here.
struct Context {
    Key field, alphabet, channel, reference, condition;
    std::array<Key, feature_count> keys{};
};

struct Observation {
    Key value;
    double baseline_bits;
};

inline void require(bool valid, const char* reason) {
    if (!valid) throw std::invalid_argument(reason);
}

inline void check_alphabet(Key n, Key reference) {
    require(n >= 2 && n <= 65536 && reference < n, "invalid alphabet or reference");
}

// Increasing absolute distance, breaking ties in favour of the lower value.
inline Key rank(Key value, Key ref, Key n) {
    check_alphabet(n, ref);
    require(value < n, "value outside alphabet");
    Key d = value > ref ? value - ref : ref - value;
    if (d == 0) return 0;
    return 1 + std::min(d-1, ref) + std::min(d-1, n-1-ref) + (value > ref && d <= ref);
}

inline Key unrank(Key index, Key ref, Key n) {
    check_alphabet(n, ref);
    require(index < n, "rank outside alphabet");
    Key right = n - 1 - ref;
    if (index <= 2 * std::min(ref, right))
        return index % 2 ? ref - (index+1)/2 : ref + index/2;
    return ref < right ? index : n-1-index;
}

struct Decision {
    double net_bits;
    bool try_encoding;
};

// Screening only. A physical writer must still compare complete byte lengths.
inline Decision screen(double gain_bits, double overhead_bits) {
    require(std::isfinite(gain_bits) && std::isfinite(overhead_bits) && overhead_bits >= 0,
            "invalid gain or overhead");
    const double net = gain_bits - overhead_bits;
    require(std::isfinite(net), "nonfinite net");
    return {net, net > 0};
}
}  // namespace dx
