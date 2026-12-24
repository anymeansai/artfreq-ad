#!/bin/bash
# Builds ad-artfreq-demo.mp4 from nothing but the plug-in and the song. About 8 minutes on 4 cores.
#
#   demo/build_g.sh <ArtFreqAdReel> <song 473.mp3> <work dir>
#
# ArtFreqAdReel   the film tool (tools/adreel)
# 473.mp3         "Talent in the Air", Diego Nava, https://mixkit.co (not in this repository: Mixkit's licence does not let it be passed on)
set -e
TOOL=$(realpath "$1"); SONG=$(realpath "$2"); mkdir -p "$3"; W=$(realpath "$3"); cd "$(dirname "$0")/.."; cut() { ffmpeg -v error -y -ss 7.868852 -i "$1" -t 44 -af volume=0.658 -ar 48000 -ac 2 -c:a pcm_f32le "$2"; }
[ -f "$W/song.wav" ] || { ffmpeg -v error -y -i "$SONG" -ar 48000 -ac 2 -c:a pcm_f32le "$W/whole.wav"; cut "$W/whole.wav" "$W/song.wav"; }          # from bar 4: drums alone
[ -f demo/moth.png ] || python3 demo/moth.py demo/moth.png
film() { xvfb-run -a -s "-screen 0 2400x1600x24" "$TOOL" "$W" --takes demo --bpm 122 --scale "$1" --song "$W/song.wav" --demo demo/$2.txt; }
film 2.25 g-fx & film 2.25 g-live & film 2.6666667 g-draw & film 2.6666667 g-type & film 2.6666667 g-drop & for j in $(jobs -p); do wait $j; done
python3 demo/mix_g.py "$W/song.wav" "$W" "$W/mix.wav" & m=$!
n=0; for r in 0-294 295-589 590-884 885-1179; do python3 demo/edit.py demo/plan_g.py "$W" "$W/part$n.mp4" --frames $r --crf 8 --preset veryfast & p[$n]=$!; n=$((n + 1)); done; for j in ${p[@]} $m; do wait $j; done
printf "file '%s'\n" "$W"/part{0,1,2,3}.mp4 > "$W/parts.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$W/parts.txt" -i "$W/mix.wav" -map 0:v -map 1:a -c:v libx264 -preset slow -crf 19 -profile:v high -pix_fmt yuv420p -color_range tv -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:a aac -b:a 320k -ar 48000 -t 39.333333 -movflags +faststart "$W/ad-artfreq-demo.mp4"
