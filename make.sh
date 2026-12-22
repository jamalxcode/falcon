#!/bin/zsh
# Rebuilds the film from the code in src/. Needs Blender 5.3 (as "blender") and ffmpeg.
#   ./make.sh preview   640 x 360   (about 15 minutes on an M3 Max)
#   ./make.sh           1920 x 1080 (about 70 minutes on an M3 Max, estimated from test frames)
# It can be stopped and started again: finished frames in build/ are kept. Delete build/ after changing the code.
set -e
cd "${0:A:h}/src"; B=../build; mkdir -p $B; bl() { blender -b --factory-startup -P "$@" }
if [[ $1 == preview ]]; then W=640 S=20 D=prev OUT=../falcon_preview.mp4; else W=1920 S=40 D=full OUT=../falcon_view.mp4; fi
for p in robe scarf hands; do [[ -f $B/man_$p.npz ]] || bl man.py -- $p; done      # the scarf needs the robe first
[[ -f $B/face.npz ]] || bl face.py
for n in {1..40}; do s=0; bl render.py -- $B/$D $W $S 0:900 100 || s=$?; (( s == 3 )) || break; done; (( s == 0 ))
bl post.py -- $B/$D $B/${D}_jpg
bl audio.py -- $B/audio.wav
ffmpeg -y -framerate 30 -i $B/${D}_jpg/p%04d.jpg -i $B/audio.wav -t 30 -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:v libx264 -preset slow -crf 17 -c:a aac -b:a 256k -movflags +faststart $OUT
