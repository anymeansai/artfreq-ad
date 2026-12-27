#!/bin/bash
# Builds the two Meta ads from nothing but the two plug-ins and the song. About 50 minutes on 4 cores, 30 of them the 3D.
#
#   meta/build_h.sh <ArtFreqAdReel> <song 445.mp3> <keys 2531.wav> <makehuman dir> <work dir>
#
# ArtFreqAdReel   the film tool (tools/adreel)
# 445.mp3         "21", Arulo, https://assets.mixkit.co/music/445/445.mp3 (not in this repository: Mixkit's licence does not let it be passed on)
# 2531.wav        "Typing on a laptop keyboard", https://assets.mixkit.co/active_storage/sfx/2531/2531.wav (the same)
# makehuman dir   base.obj, default.mhskel, default_weights.mhw (CC0); only needed if meta/face.png is to be made again
set -e
TOOL=$(realpath "$1"); SONG=$(realpath "$2"); KEYS=$(realpath "$3"); MH=$4; mkdir -p "$5"; W=$(realpath "$5"); cd "$(dirname "$0")/.."; mkdir -p "$W/takes"; D="$W/takes"
# the song from bar 15, 1.5 dB down (the file's peaks are above full scale), and steady noise as long
ffmpeg -v error -y -i "$SONG" -ar 48000 -ac 2 -c:a pcm_f32le "$W/whole.wav"
python3 - "$W" <<'P'
import sys, soundfile as sf, numpy as np
w = sys.argv[1]; x, r = sf.read(w + '/whole.wav', dtype='float32'); a = round((15 * 240 / 135 - .002) * r); y = x[a:a + 36 * r] * 10 ** (-1.5 / 20); y[:480] *= np.linspace(0, 1, 480)[:, None]; sf.write(w + '/song.wav', y, r, subtype='FLOAT')
n = 36 * r; F = np.fft.rfft(np.random.default_rng(7).standard_normal(n)); z = np.fft.irfft(F / np.sqrt(np.maximum(np.fft.rfftfreq(n, 1 / r), 20)), n); z *= .1 / z.std(); sf.write(w + '/noise.wav', np.stack([z, z], 1).astype(np.float32), r, subtype='FLOAT')
P
[ -f meta/face.png ] || { python3 meta/face_open.py "$MH" "$W" .78; cp "$W/face-078.png" meta/face.png; }
# the plug-ins, filmed one after the other. Every take has to say "All checks passed". Two of ArtFreq started in the same second show its licence screen.
film() { xvfb-run -a -s "-screen 0 5000x3400x24" "$TOOL" "$D" --takes demo --bpm 135 --scale "$1" --song "$2" --demo "$3"; }
cp meta/h-cut.txt "$W/h-cut-noise.txt"          # once more over noise: exactly what ArtFreq FX takes out, for the 3D
for t in "3.5 h-type" "2.3 h-pics" "2.3 h-tag" "3 h-cut" "2 h-face" "1 h-face-play" "1.5 h-eyes"; do film ${t% *} "$W/song.wav" meta/${t#* }.txt; done; film 1 "$W/noise.wav" "$W/h-cut-noise.txt"
# the words ArtFreq wrote are in hero/assets/words (tools/adreel --takes f-words --scale 3 --font 1 --words 500,2500,0,30 --text "a|b")
python3 meta/mix_h.py "$W/song.wav" "$D" "$W" "$KEYS"
python3 meta/heights_h.py "$W/song.wav" "$D" "$W/land.npz" "$W/noise.wav"
mkdir "$W/3d"          # it has to be new: pictures that are there already are skipped
for s in "open 0-67" "drop 160-213" "holes 427-480" "face 0-67"; do python3 meta/scene_h.py "$W/land.npz" "$W/3d/${s% *}" ${s% *} --frames ${s#* }; done
meta/finish_h.sh "$W" "$D" "$W/3d" "$W"
