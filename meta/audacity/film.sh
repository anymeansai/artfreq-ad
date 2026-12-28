#!/bin/bash
# films the real Audacity playing one or two files: film.sh <name> <wav> [<wav 2>]
# writes <name>.mkv + <name>.json into $OUT. STILL=<png> only takes a picture. SPEC="Range=60 Gain=20" changes Audacity's spectrogram settings.
# HEIGHT=780 (points, 860 with two files). Only one at a time: Audacity has one script pipe per user.
set -eu; name=$1; shift; f=(); for x in "$@"; do f+=("$(realpath "$x")"); done; set -- "${f[@]}"
here=$(cd "$(dirname "$0")" && pwd); cd "$here"; mkdir -p work; exec 9>work/lock; flock 9
OUT=$(realpath "${OUT:?where the films go}")
F=$(mktemp -d "$here/work/$name.XXXXXX"); W=; names=("Beat + ArtFreq" "Beat + ArtFreq FX"); t=(); i=0
for f in "$@"; do ffmpeg -v error -y -i "$f" -ac 1 -c:a pcm_s24le "$F/${names[$i]}.wav"; t+=("$F/${names[$i]}.wav"); i=$((i+1)); done
export SEC=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$F/${names[0]}.wav")
export DISP=${DISP:-:87}; export DISPLAY=$DISP; trap '[ -z "$W" ] || bash session.sh stop "$W"' EXIT
[ $# = 2 ] && export HEIGHT=${HEIGHT:-860}
for go in 1 2 3 4 5; do
  W=$F/$go; mkdir "$W"
  bash session.sh start "$W" 9>&-
  if [ -n "${STILL:-}" ]; then python film.py "$W" - "$STILL" "${t[@]}"; exit; fi
  python film.py "$W" "$W/raw.mkv" "$W/still.png" "${t[@]}"
  bash session.sh stop "$W"
  python pick.py "$W/raw.mkv" "$W/still.png" "$OUT/$name" $# && exit 0
  sleep 2
done
echo "no clean recording in 5 tries: is the machine busy?"; exit 1
