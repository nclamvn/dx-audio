#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
CXX="${CXX:-c++}"
if [ "${1:-dx}" = "packMP3" ]; then
  "$CXX" -O3 -w -std=gnu++11 -DUNIX upstream/*.cpp -o packMP3
else
  python3 generate.py
  "$CXX" -O3 -w -std=gnu++11 -DUNIX -Iupstream dx.cpp upstream/{bitops,aricoder,huffmp3}.cpp -o dx
fi
