#!/usr/bin/env bash
# Run from anywhere. Only writes into falcon_v2/build and the two v2 movies.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p build
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-8}"
blender_bin="${BLENDER:-blender}"
python_bin="${PYTHON:-python3}"
mode="${1:-full}"
case "$mode" in
  full) width=1920 ;;
  preview) width=640 ;;
  *) echo "Usage: ./make.sh [full|preview]" >&2; exit 2 ;;
esac
run_blender() {
  "$blender_bin" -b -t "$OMP_NUM_THREADS" --factory-startup --python-exit-code 1 -P "$@"
}
"$python_bin" src/check.py
run_blender src/check.py -- --rig
# Keep the cache tied to its source. Discard only the program's own intermediate
# files after a source change. All files from Falcon View stay outside this tree.
version=$("$python_bin" - <<'PY'
from pathlib import Path
from hashlib import sha256
h=sha256()
for p in sorted(Path('src').glob('*')):
    if p.is_file():
        h.update(p.name.encode())
        h.update(p.read_bytes())
print(h.hexdigest())
PY
)
if [[ ! -f build/version || "$(cat build/version)" != "$version" ]]; then
  rm -f build/cache/*.bin build/f{640,1920}/1????.ppm build/{face,man_robe,man_scarf,man_hands}.npz build/cached
  printf '%s\n' "$version" >build/version
fi
for part in robe scarf hands; do
  [[ -s "build/man_$part.npz" ]] || run_blender src/man.py -- "$part"
done
[[ -s build/face.npz ]] || run_blender src/face.py
if [[ ! -f build/cached ]]; then
  run_blender src/export.py
  "$python_bin" src/dust.py
  touch build/cached
fi
"$python_bin" src/audio.py build/audio.wav
link=(-lembree4)
if [[ "$(uname -s)" == Linux ]]; then link=(-l:libembree4.so.4); fi
"${CXX:-g++}" -O3 -std=c++17 -march=native -ffast-math -fopenmp -Wall src/render.cpp "${link[@]}" -o build/render
build/render "$width"
./encode.sh "$width"
