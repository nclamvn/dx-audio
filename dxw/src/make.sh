set -euo pipefail
A=$(realpath "$1")
test ! -e "$A/build/weights.dx63"
g++ -O3 -std=c++17 -march=native -fopenmp -I"$A/src" -I../added -Ilab/prev/base/dx54 -Ilab/prev/base/ram -Ilab/prev/base/versions/DXW5-V5.2/gate50 "$A/src/make.cpp" -o "$A/build/make" -lcrypto -lzstd
OMP_NUM_THREADS=6 OMP_STACKSIZE=8M "$A/build/make" build/q30.idx bulk/q30.dx62 "$A/build/weights.tmp" "$A/build/model.idx"
mv "$A/build/weights.tmp" "$A/build/weights.dx63"
