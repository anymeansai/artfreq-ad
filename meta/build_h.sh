#!/bin/bash
# Builds Ad H (the Meta ad) from nothing but the two plug-ins and the song. About 45 minutes on 4 cores, 35 of them the 3D.
#
#   meta/build_h.sh <ArtFreqAdReel> <song 445.mp3> <keys 2531.wav> <makehuman dir> <work dir>
#
# ArtFreqAdReel   the film tool (tools/adreel)
# 445.mp3         "21", Arulo, https://assets.mixkit.co/music/445/445.mp3 (not in this repository: Mixkit's licence does not let it be passed on)
# 2531.wav        "Typing on a laptop keyboard", https://assets.mixkit.co/active_storage/sfx/2531/2531.wav (the same)
# makehuman dir   base.obj, default.mhskel, default_weights.mhw (CC0); only needed if meta/face.png is to be made again
set -e
TOOL=$(realpath "$1"); SONG=$(realpath "$2"); KEYS=$(realpath "$3"); MH=$4; mkdir -p "$5"; W=$(realpath "$5"); cd "$(dirname "$0")/.."; mkdir -p "$W/takes"; D="$W/takes"
all() { for j in "$@"; do wait $j; done; }
# the song from bar 14, 1.5 dB down (the file's peaks are above full scale), and the same all but silent
ffmpeg -v error -y -i "$SONG" -ar 48000 -ac 2 -c:a pcm_f32le "$W/whole.wav"
python3 - "$W" <<'P'
import sys, soundfile as sf, numpy as np
w = sys.argv[1]; x, r = sf.read(w + '/whole.wav', dtype='float32'); a = round((14 * 240 / 135 - .002) * r); y = x[a:a + 36 * r] * 10 ** (-1.5 / 20); y[:480] *= np.linspace(0, 1, 480)[:, None]
sf.write(w + '/song.wav', y, r, subtype='FLOAT'); sf.write(w + '/quiet.wav', y * 1e-5, r, subtype='FLOAT')
P
[ -f meta/face.png ] || { python3 meta/face_open.py "$MH" "$W" .78; cp "$W/face-078.png" meta/face.png; }
# the plug-ins, filmed. Every take has to say "All checks passed".
film() { xvfb-run -a -s "-screen 0 4000x3000x24" "$TOOL" "$D" --takes demo --bpm 135 --scale "$1" --song "$2" --demo "$3"; }
cp meta/h-fx.txt "$W/h-only.txt"          # once more over next to nothing: what ArtFreq FX alone puts in
film 2 "$W/song.wav" meta/h-fx.txt & a=$!; film 4 "$W/song.wav" meta/h-fx-box.txt & b=$!; film 2 "$W/song.wav" meta/h-face.txt & c=$!; all $a $b $c
film 1.5 "$W/quiet.wav" "$W/h-only.txt" & a=$!; (cd meta; film 1.5 "$W/song.wav" h-eyes.txt) & b=$!; all $a $b
# the words ArtFreq wrote are in hero/assets/words (tools/adreel --takes f-words --scale 3 --font 1 --words 500,2500,0,30 --text "...")
python3 meta/mix_h.py "$W/song.wav" "$D" "$W/mix.wav" -3 "$KEYS"
python3 meta/heights_h.py "$D" "$W/land.npz"
mkdir "$W/3d"          # it has to be new: pictures that are there already are skipped
python3 meta/scene_h.py "$W/land.npz" "$W/3d" copy --frames 0-79; python3 meta/scene_h.py "$W/land.npz" "$W/3d" maya --frames 213-267; python3 meta/scene_h.py "$W/land.npz" "$W/3d" face --frames 360-427
meta/finish_h.sh "$W" "$D" "$W/3d" "$W/mix.wav"
