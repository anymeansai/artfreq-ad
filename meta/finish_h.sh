#!/bin/bash
# From the takes to the two films. ArtFreq FX and the end (pictures 320-453 and 533-639) are the same in both.
#   meta/finish_h.sh <work dir> <takes dir> <dir of mix-tag.wav and mix-face.wav>
W=$(realpath "$1"); D=$(realpath "$2"); M=$(realpath "$3"); cd "$(dirname "$0")/.." || exit 1; rm -rf "$W/parts"; mkdir -p "$W/parts"
part() { python3 meta/edit_h.py "$D" "$W/parts/$1.mkv" --ad "$2" --frames "$3" --crf 6; }
J=(); for p in tag0:tag:0-106 tag1:tag:107-212 tag2:tag:213-319 face0:face:0-106 face1:face:107-212 face2:face:213-319 both3:tag:320-453 tag4:tag:454-532 face4:face:454-532 both5:tag:533-639; do
  IFS=: read -r n a f <<< "$p"; part $n $a $f & J+=($!); [ ${#J[@]} = 4 ] && { wait ${J[0]} || exit 1; J=("${J[@]:1}"); }; done
for j in ${J[@]}; do wait $j || exit 1; done; J=()
for a in tag face; do
  printf "file '%s'\n" "$W"/parts/${a}{0,1,2}.mkv "$W/parts/both3.mkv" "$W/parts/${a}4.mkv" "$W/parts/both5.mkv" > "$W/parts/$a.txt"
  ffmpeg -v error -y -f concat -safe 0 -i "$W/parts/$a.txt" -i "$M/mix-$a.wav" -map 0:v -map 1:a -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p -color_range tv -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:a aac -b:a 320k -ar 48000 -t 21.333333 -movflags +faststart "$W/ad-artfreq-meta-$a.mp4" & J+=($!)
done; for j in ${J[@]}; do wait $j || exit 1; done
