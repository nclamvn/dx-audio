set -euo pipefail
A=$(realpath "$1");P=$PWD
(
 cd lab/prev
 source <(head -n4 src/link.sh)
 g++ -I"$P/build" "${flags[@]}" -march=native -I"$A/src" -I../src -I"$P/src" -I"$P/v58/src" -I"$P/../added" -ffunction-sections -Wl,--gc-sections "$A/src/layers.cpp" -lcrypto -lzstd -o "$A/build/layers"
)
python -u "$A/src/layers.py"
