#!/bin/bash
# From the pictures to the two films. They differ up to 10.67 s (picture 320) and are the same from there.
#   meta/finish_h.sh <work dir> <takes dir> <3D dir> <dir of mix-tag.wav and mix-face.wav>
set -e
W=$(realpath "$1"); D=$(realpath "$2"); P=$(realpath "$3"); M=$(realpath "$4"); cd "$(dirname "$0")/.."; rm -rf "$W/parts"; mkdir -p "$W/parts"
part() { python3 meta/edit_h.py "$D" "$P" "$W/parts/$1.mkv" --ad "$2" --frames "$3" --crf 6 $5; }
set +e; J=(); for a in tag face; do for k in 0:0-106 1:107-212 2:213-319; do part $a${k%%:*} $a ${k#*:} & J+=($!); [ ${#J[@]} = 4 ] && { wait ${J[0]} || exit 1; J=("${J[@]:1}"); }; done; done
for k in 0:320-426 1:427-532 2:533-639; do part both${k%%:*} tag ${k#*:} & J+=($!); wait ${J[0]} || exit 1; J=("${J[@]:1}"); done
for j in ${J[@]}; do wait $j || exit 1; done; J=()
for a in tag face; do
  printf "file '%s'\n" "$W"/parts/${a}{0,1,2}.mkv "$W"/parts/both{0,1,2}.mkv > "$W/parts/$a.txt"
  ffmpeg -v error -y -f concat -safe 0 -i "$W/parts/$a.txt" -i "$M/mix-$a.wav" -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p -color_range tv -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:a aac -b:a 320k -ar 48000 -t 21.333333 -movflags +faststart "$W/ad-artfreq-meta-$a.mp4" & J+=($!)
done; for j in ${J[@]}; do wait $j || exit 1; done
