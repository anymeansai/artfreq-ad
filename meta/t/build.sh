#!/bin/bash
# build.sh <ArtFreqAdReel> <471.mp3, Mixkit's "Rising Forest"> <2531.wav> <work dir>     about 40 minutes on 4 cores
set -e; cd "$(dirname "$0")/../.."; A=$(realpath "$1") G=$(realpath "$2") K=$(realpath "$3"); mkdir -p "$4"; W=$(realpath "$4"); mkdir -p $W/v $W/p
ffmpeg -v error -y -i "$G" -ar 48000 -ac 2 -c:a pcm_f32le $W/whole.wav
python3 - $W <<'P'
import sys, numpy as np, soundfile as sf
W = sys.argv[1]; x, sr = sf.read(W + '/whole.wav', dtype='float32'); x *= .6; b = lambda n: round(n * 4 * 60 / 124 * sr); put = lambda n, y: sf.write(f'{W}/{n}.wav', y, sr, subtype='FLOAT')          # .6: ArtFreq FX must not clip
def edit(to, frm): y = x.copy(); n = b(to + 2) - b(to); y[b(to):b(to) + n] = x[b(frm):b(frm) + n]; return y
put('song', edit(6, 8)); put('song-drop', edit(22, 24)); put('song-bar', np.concatenate([x[:b(1)], x]))          # ArtFreq FX shows the two bars it heard last: before each drop's shot it hears the drop; and the song one bar later, for takes that begin on an odd bar
P
film() { xvfb-run -a -s "-screen 0 5000x3400x24" "$A" $W/v --takes demo --bpm 124 --scale $1 --song $W/${3:-song}.wav --demo meta/t/$2.txt | tail -1 | grep "All checks passed"; }; export -f film; export A W
printf '%s\n' "4 t-open" "4.6 t-cut song-drop" "3.6 t-density" "3.6 t-level" "3 t-cuts song-drop" "3 t-modes song-bar" "2.6 t-image" "2.6 t-claws" "4 t-logo" "3 t-depth song-bar" "2.6 t-text" "2.6 t-contrast" "4.5 t-name" "1.5 t-card" | xargs -P 4 -I{} bash -c 'film {}'
python3 meta/v3/turn.py $W/v t-density 609 116 .083 $W/turn-d.json > /dev/null; python3 meta/v3/turn.py $W/v t-level 986 88 .5 $W/turn-l.json > /dev/null          # how far the two dials are turned
plate() { SCALE=$4 THREADS=2 python3 meta/v3/plate.py $W/p $1 $2 $3 ${8:-all} meta/v3/af-mat.png $5 $6 $7; }          # density, contrast, level as the knobs stand: 0 to 1
(plate x-dens base 14 .75 $W/turn-d.json .55 .833 0; plate x-dens map 1 1 .083 .55 .833 0; plate x-open base 14 .75 .583 .55 .833; plate x-cut map 1 1 .583 .55 .833; plate x-logo map 1 1 .583 .55 .833; plate endl base 14 .75 .583 .55 .833; plate endl map 1 1 .583 .55 .833) &
(plate x-level base 14 .75 .675 .55 $W/turn-l.json 0; plate x-level map 1 1 .675 .55 .5 0; plate x-depth base 14 .75 .583 .55 .833 0; plate x-depth map 1 1 .583 .55 .833 0; plate x-cut base 14 .75 .583 .55 .833; plate x-logo base 14 .75 .583 .55 .833; plate x-open map 1 1 .583 .55 .833; plate endr base 14 .75 .583 .55 .833; plate endr map 1 1 .583 .55 .833) & wait
python3 meta/t/mix.py $W/whole.wav $W/v "$K" $W
bash meta/t/finish.sh $W ad-artfreq-meta-tiger.mp4
