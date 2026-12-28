#!/bin/bash
# Builds the two Meta ads from nothing but the two plug-ins, Audacity and the song. About 25 minutes on 4 cores.
#
#   meta/build_h.sh <ArtFreqAdReel> <song 445.mp3> <keys 2531.wav> <work dir>
#
# ArtFreqAdReel   the film tool (tools/adreel)
# 445.mp3         "21", Arulo, https://assets.mixkit.co/music/445/445.mp3 (not in this repository: Mixkit's licence does not let it be passed on)
# 2531.wav        "Typing on a laptop keyboard", https://assets.mixkit.co/active_storage/sfx/2531/2531.wav (the same)
# Needed besides: xvfb, audacity (3.4), jackd2, openbox, xdotool, x11-xserver-utils; python with numpy scipy opencv-python-headless pillow soundfile pyloudnorm.
set -e
TOOL=$(realpath "$1"); SONG=$(realpath "$2"); KEYS=$(realpath "$3"); mkdir -p "$4"; W=$(realpath "$4"); cd "$(dirname "$0")/.."; mkdir -p "$W/takes"; D="$W/takes"
# the song from bar 15, 1.5 dB down (the file's peaks are above full scale)
ffmpeg -v error -y -i "$SONG" -ar 48000 -ac 2 -c:a pcm_f32le "$W/whole.wav"
python3 - "$W" <<'P'
import sys, soundfile as sf, numpy as np
w = sys.argv[1]; x, r = sf.read(w + '/whole.wav', dtype='float32'); a = round((15 * 240 / 135 - .002) * r); y = x[a:a + 36 * r] * 10 ** (-1.5 / 20); y[:480] *= np.linspace(0, 1, 480)[:, None]; sf.write(w + '/song.wav', y, r, subtype='FLOAT')
P
# the plug-ins, filmed one after the other. Every take has to say "All checks passed", and its pictures have to be looked at (a late mouse event once drew a stray stroke). Two of ArtFreq started within 4 seconds of each other crash.
film() { xvfb-run -a -s "-screen 0 5000x3400x24 $4" $5 "$TOOL" "$D" --takes demo --bpm 135 --scale "$1" --song "$2" --demo "$3"; sleep 4; }
for t in "3 i-tag" "3 i-draw" "3 i-face" "3 i-text" "2.3 i-play-tag" "1.5 i-play-face"; do film ${t% *} "$W/song.wav" meta/${t#* }.txt; done
film 4 "$W/song.wav" meta/i-cut.txt "-dpi 384" "python3 meta/hidpi.py"          # 4 pixels a point: ArtFreq FX then measures its canvas once, at the size it is filmed at
# the words ArtFreq wrote are in hero/assets/words (tools/adreel --takes f-words --scale 3 --font 1 --words 500,2500,0,30 --text "a|b")
python3 meta/mix_h.py "$W/song.wav" "$D" "$W" --beats && OUT="$D" WAVS="$W" bash meta/audacity/all.sh          # the finished beats, played by Audacity
python3 meta/mix_h.py "$W/song.wav" "$D" "$W" "$KEYS"
meta/finish_h.sh "$W" "$D" "$W"
