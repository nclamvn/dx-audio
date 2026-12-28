set -euo pipefail
A=$(realpath "$1")
g++ -std=c++17 -O3 -march=native -fopenmp -I"$A/src" -Ibuild -Ilab/prev/base/versions/DXW5-V5.2/gate50 "$A/src/verify.cpp" -o "$A/build/verify" -lcrypto -lzstd
python -u "$A/src/proof.py"
