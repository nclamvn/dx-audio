#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE DX58_POLICY DX63_PLAN
cd "$(dirname "$0")"
BASE=$PWD
cmd=${1:-check}
export PYTHONPATH="${PYTHONPATH:-}"
if [[ "$cmd" == check ]];then
  python -B verify.py
  exit
fi
if [[ "$cmd" == setup ]];then
  sha256sum --quiet -c SHA256SUMS
  test ! -e work
  mkdir -p work
  cp -R src work/
  mkdir -p work/{results,logs,stats,build}
  unzip -q archives/DXW5-V6.2.zip -d work/
  cd work/DXW5-V6.2
  bash reproduce.sh dx | tee ../logs/base.log
  root=$(find "$PWD" -maxdepth 1 -name 'run.*' -type d -print -quit)
  cd "$root/DXW5-V6.1"
  echo "${PWD#"$BASE/"}" > "$BASE/work/engine.txt"
  source v58/env
  A="$BASE/work"
  python -u ../added/package.py stock
  bash "$A/src/compile.sh" "$A" stock
  bash "$A/src/compile.sh" "$A" dx
  bash "$A/src/make.sh" "$A"
  python "$A/src/envelope.py" seal
  bash "$A/src/proof.sh" "$A"
  python "$A/src/review_inputs.py"
  echo "Setup done."
  exit
fi
if [[ "$cmd" == restore ]]; then [[ ${2:-} = /* && -d "$2" ]] || { echo "Use an absolute path to an empty directory"; exit 2; }; fi
A="$BASE/work"
cd "$BASE/$(cat "$A/engine.txt")"
source v58/env
shift
case "$cmd" in
  bench) python -u "$A/src/repeat.py" long short cold controls ;;
  full) python -u "$A/src/repeat.py" extended ;;
  analyze) python "$A/src/collect.py" ;;
  chat) python "$A/src/chat63.py" "$@" ;;
  proof) bash "$A/src/proof.sh" "$A" ;;
  restore) python "$A/src/proof.py" "$(realpath "$1")" ;;
  audit) bash "$A/src/stream.sh" "$A" "$@" ;;
  layers)
  python ../added/get_middle.py
  python "$A/src/ood.py" meta
  for k in llama gemma;do python "$A/src/ood.py" "$k";done
  bash "$A/src/layers.sh" "$A"
  ;;
  *) echo "Use check, setup, chat, bench, full, analyze, audit, layers, proof or restore"; exit 2;;
esac
