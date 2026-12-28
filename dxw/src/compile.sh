set -euo pipefail
P=$PWD
A=$(realpath "$1")
python "$A/src/runner.py" "$A"
cd lab/prev
source <(head -n4 src/link.sh)
flags+=(-march=native -I"$A/src" -I../src -I"$P/src" -I"$P/build" -I"$P/v58/src" -I"$P/../added")
src="$A/build/main63.cpp"
linkdx=(build/src/libllama.a build/ggml/src/libggml.a build/ggml/src/libggml-cpu.a)
case "$2" in
stock)
 g++ "${flags[@]}" -DSTOCK "$src" clean/libllama.a build/ggml/src/libggml.a clean/libggml-cpu.a "${libs[@]}" -o "$A/build/S"
 g++ "${flags[@]}" "$src" "$P/build/bridge62.o" "${linkdx[@]}" "${libs[@]}" -o "$A/build/A"
 ;;
dx)
 g++ -I"$P/build" "${flags[@]}" -c "$A/src/bridge.cpp" -o "$A/build/dx.o"
 for key in D F;do opt=-DDIRECT;if [[ $key = F ]];then opt=-DMATCHED;fi
 g++ "${flags[@]}" "$opt" "$src" "$A/build/dx.o" "${linkdx[@]}" "${libs[@]}" -o "$A/build/$key"
 done;;
esac
