set -euo pipefail
A=$(realpath "$1")
sed '/^int main(/,$d' "$A/src/make.cpp" > "$A/build/repack.inc"
g++ -O3 -march=native -std=c++17 -fopenmp -Wno-deprecated-declarations -I"$A/build" -I"$A/src" -I../added -Ibuild -Ilab/prev/base/versions/DXW5-V5.2/gate50 "$A/src/stream.cpp" -o "$A/build/stream" -lcrypto -lzstd
ulimit -c 0
shift
python -u "$A/src/stream.py" "$@"
