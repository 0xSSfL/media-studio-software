#!/bin/bash
set -eu
mkdir -p output-render patch-render actual
# Original source produced three segments, then targeted opening correction.
cp source/s05.py source/s05-final-save.py
trap 'mv -f source/s05-final-save.py source/s05.py' EXIT
cp S05-initial-render-source.py source/s05.py
python render_hd.py 0 410
python render_hd.py 410 820
python render_hd.py 820 1237
mv source/s05-final-save.py source/s05.py
trap - EXIT
python render_open_patch.py 0 144
python render_open_patch.py 144 176
python assemble_verify.py
