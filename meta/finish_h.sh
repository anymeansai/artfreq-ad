#!/bin/bash
# From the pictures to the three films: the same ad with three different openings (a, b, c), all joined at 2.67 s.
#   meta/finish_h.sh <work dir> <takes dir> <3D dir> <mix.wav>
set -e
W=$(realpath "$1"); D=$(realpath "$2"); P=$(realpath "$3"); MIX=$(realpath "$4"); cd "$(dirname "$0")/.."; mkdir -p "$W/parts"; k=0; J=()
for r in 0-79 80-219 220-359 360-499 500-639; do python3 meta/edit_h.py "$D" "$P" "$MIX" "$W/parts/a$k.mkv" --open a --frames $r --crf 6 & J+=($!); k=$((k + 1)); [ $k = 3 ] && { for j in ${J[@]}; do wait $j; done; J=(); }; done
for o in b c; do python3 meta/edit_h.py "$D" "$P" "$MIX" "$W/parts/${o}0.mkv" --open $o --frames 0-79 --crf 6 & J+=($!); done; for j in ${J[@]}; do wait $j; done
for o in a b c; do
  printf "file '%s'\n" "$W/parts/${o}0.mkv" "$W"/parts/a{1,2,3,4}.mkv > "$W/parts/$o.txt"
  ffmpeg -v error -y -f concat -safe 0 -i "$W/parts/$o.txt" -i "$MIX" -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p -color_range tv -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:a aac -b:a 320k -ar 48000 -t 21.333333 -movflags +faststart "$W/ad-artfreq-meta-$o.mp4" & J+=($!)
done; wait
