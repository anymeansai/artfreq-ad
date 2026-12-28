#!/bin/bash
# finish.sh <work dir> <out.mp4> [--no-words]     the edit in pieces, three at a time (four need more than 15 GB), and the sound
set -e; cd "$(dirname "$0")/../.."; W=$(realpath "$1") O=$2 X=$3 D=$(realpath "$1")/parts$3; mkdir -p "$D"; export W X D
R="0-29 30-59 60-89 90-116 117-203 204-290 291-377 378-464 465-522 523-580 581-638 639-696 697-768 769-841 842-885 886-929 930-958 959-987 988-1016 1017-1045 1046-1132 1133-1219 1220-1335 1336-1451 1452-1509 1510-1567 1568-1596 1597-1625 1626-1654 1655-1681 1682-1707 1708-1793 1794-1879"
printf '%s\n' $R | xargs -P 3 -I{} bash -c '[ -s $D/{}.mp4 ] || { python3 meta/t/edit.py $W/v $W/p $D/{}.part.mp4 --frames {} $X && mv $D/{}.part.mp4 $D/{}.mp4; }'
for r in $R; do echo "file '$D/$r.mp4'"; done > $D/list.txt
S="-i $W/mix.wav -c:a aac -b:a 320k"; [ -z "$X" ] || S=-an
ffmpeg -v error -y -f concat -safe 0 -i $D/list.txt $S -c:v libx264 -preset medium -crf 18 -profile:v high -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -movflags +faststart "$O"
