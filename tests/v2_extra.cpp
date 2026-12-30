// DX-Audio V2 legacy state contract, issue #1. LGPL-3.0-or-later.
#include <cassert>
#include <cstdlib>
#include "pmp3tbl.h"
#include "bitops.h"
#include "aricoder.h"
#include "mixer.hpp"

int main() {
    unsigned char *history = dx::matches[0].buffer;
    history[4] = 0x55;
    dx::matches[1].buffer[0] = 0x66;

    dx::setExtra(575, 0x1234);
    assert(history[0] == 0 && history[1] == 0);
    dx::setExtra(576, 0x0708);
    dx::setExtra(577, 0x090a);
    assert(history[0] == 8 && history[1] == 7);
    assert(history[2] == 10 && history[3] == 9);
    assert(history[4] == 0x55 && dx::matches[1].buffer[0] == 0x66);

    // Changes made by the match predictor must be visible in both words.
    history[0] = 1;
    history[3] = 2;
    assert(dx::getExtra(575) == 0x1234);
    assert(dx::getExtra(576) == 0x0701);
    assert(dx::getExtra(577) == 0x020a);
    dx::setExtra(577, 0);
    assert(history[2] == 0 && history[3] == 0);
    assert(dx::getExtra(576) == 0x0701);
}
