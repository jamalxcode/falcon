#!/usr/bin/env bash
# The published preview always comes from the exact full-resolution cut.
set -euo pipefail
cd "$(dirname "$0")"
width="${1:-1920}"
case "$width" in
  1920) movie=../falcon_v2.mp4 ;;
  640) movie=../falcon_v2_preview.mp4 ;;
  *) exit 2 ;;
esac
for ((i=10000;i<10900;i++)); do
    [[ -s "build/f$width/$i.ppm" ]] || { echo "Missing frame $i" >&2; exit 1; }
done
color=(-colorspace bt709 -color_primaries bt709 -color_trc bt709)
ffmpeg -loglevel error -y -framerate 30 -start_number 10000 -i "build/f$width/%05d.ppm" -i build/audio.wav \
  -t 30 -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" "${color[@]}" \
  -c:v libx264 -preset medium -crf 18 -maxrate 14M -bufsize 21M -c:a aac -b:a 256k \
  -metadata title="Falcon v2" -movflags +faststart build/master.tmp.mp4
[[ "$(ffprobe -v error -select_streams v:0 -show_entries stream=nb_frames -of csv=p=0 build/master.tmp.mp4)" == 900 ]]
mv build/master.tmp.mp4 "$movie"
if [[ "$width" == 1920 ]]; then
  ffmpeg -loglevel error -y -i "$movie" -vf "scale=640:360:flags=lanczos" "${color[@]}" \
    -c:v libx264 -preset medium -crf 21 -c:a aac -b:a 160k -movflags +faststart build/preview.tmp.mp4
  mv build/preview.tmp.mp4 ../falcon_v2_preview.mp4
fi

# Optional smaller 1080p distribution copy, retaining the high-bitrate master.
if [[ "$width" == 1920 && "${WEB_COPY:-0}" == 1 ]]; then
  mkdir -p build/web
  ffmpeg -loglevel error -y -framerate 30 -start_number 10000 -i "build/f1920/%05d.ppm" -i build/audio.wav \
    -t 30 -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" "${color[@]}" \
    -c:v libx264 -preset medium -crf 24 -maxrate 2600k -bufsize 3800k -c:a aac -b:a 192k \
    -metadata title="Falcon v2" -movflags +faststart build/web/falcon_v2.mp4
fi
