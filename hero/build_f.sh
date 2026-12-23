#!/bin/bash
# build_f.sh <work dir> <ArtFreqAdReel binary>: Ad F from nothing. Python: bpy 5.3 numpy scipy opencv OpenImageIO pillow soundfile.
# Rendering takes hours on a small machine; the renderer skips frames that are already there.
set -e; W=$(realpath "$1"); BIN=$(realpath "$2"); H=$(cd "$(dirname "$0")" && pwd); T="$H/tools"; reel() { xvfb-run -a -s "-screen 0 2400x1600x24" "$BIN" "$@"; }
mkdir -p "$W"/{mh,main,rec,cap,render}

# 1. the face: MakeHuman's head (CC0), eyes closed, as a depth picture for each of the two windows
M=https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data
[ -e "$W/mh/base.obj" ] || { curl -fsS -o "$W/mh/base.obj" $M/3dobjs/base.obj; curl -fsS -o "$W/mh/default.mhskel" $M/rigs/default.mhskel; curl -fsS -o "$W/mh/default_weights.mhw" $M/rigs/default_weights.mhw; }
python3 "$T/face.py" "$W/mh" "$W/head.png"
python3 "$T/face_picture.py" "$W/head.npy" "$W/fx.png" .80 .90 .02; python3 "$T/face_picture.py" "$W/head.npy" "$W/main/face.png" .78 1.12 .045
python3 "$T/melody.py" "$W/line.txt"; cp "$W/fx.png" "$H/assets/tex/pic-fx.png"; cp "$W/main/face.png" "$H/assets/tex/pic-main.png"; python3 "$T/sheet_pictures.py" "$H/assets/tex"

# 2. the track (Rising Forest), 7.5 dB down so that ArtFreq FX has room: 64 beats with the drop on beat 32, and what comes after for the opening
[ -e "$W/sounds/track.mp3" ] || sh "$H/fetch_sounds.sh" "$W/sounds"
cut() { ffmpeg -v error -y -ss "$1" -i "$W/sounds/track.mp3" -t "$2" -ar 48000 -ac 2 -af volume=-7.5dB -c:a pcm_s24le "$W/$3.wav"; }
cut 30.96932 31.2 song; cut 61.93706 8.2 hook; cut 46.45319 15.7 drop; cut 42.58222 7.8 before

# 3. the plug-ins at work: the song through ArtFreq FX, ArtFreq alone, and both windows at 8 times their size
FX=0,1,100,20000,160,3,-80,55,-4.5,100,20000
reel "$W/rec" --takes f-carve --scale 1 --song "$W/song.wav" --pic "-,$W/fx.png,$W/fx.png,-" --mode carve,carve,carveDraw,carve --at 0,32,40,56 --fx $FX
reel "$W/rec" --takes f-carve --scale 1 --name f-hook --song "$W/hook.wav" --pic "$W/fx.png" --mode carveDraw --at 0 --fx $FX
reel "$W/rec" --takes f-type --scale 3 --song "$W/song.wav" --pic "$W/fx.png" --fx $FX --text "YOUR NAME|HERE" --words 160,14000,-8,320          # its window, filmed, and the song you hear
mkdir -p "$W/words" "$H/assets/words"; reel "$W/words" --takes f-words --scale 3 --font 1 --words 500,2500,0,30 --text "We put a face|in this song|ArtFreq plays|what you draw|You can drop in|a picture too|ArtFreq FX goes|on your mix"
k=0; for n in we-put-a-face in-this-song artfreq-plays what-you-draw you-can-drop-in a-picture-too artfreq-fx-goes on-your-mix; do cp "$W/words/f-words-$k.png" "$H/assets/words/$n.png"; k=$((k + 1)); done
reel "$W/cap" --takes f-ui --scale 8 --song "$W/drop.wav" --pic "$W/fx.png" --fx $FX
mkdir -p "$W/cap/song"; reel "$W/cap/song" --takes f-ui --scale 8 --song "$W/before.wav" --pic "$W/fx.png" --fx $FX; cp "$W/cap/song/f-ui-song.png" "$W/cap/"          # the song before the drop, as beats 24 to 32 have it
reel "$W/cap" --takes f-main --scale 8 --pic "$W/main/face.png" --curve "$W/line.txt" --fx 0,1,200,8000,160,3,-80,50,0,200,8000
cp "$W/cap/f-line.wav" "$W/cap/f-face.wav" "$W/rec/"; python3 "$T/prep_fx.py" "$W/cap"

# 4. sound -> landscape, sound -> mix, film
python3 "$T/landscapes.py" "$W/rec" "$H/f/passes.npz" "$W/main/face.png"
python3 "$T/mix_f.py" "$W/rec" "$W/sounds" "$W/mix.wav"
python3 "$H/scene/carve.py" --out "$W/render" --frames 0-544:8,4-548:8,2-550:4,1-551:2 --spp 9 --low 9          # from coarse to fine: mistakes show early
python3 "$T/comp.py" "$W/render" "$W/master.mp4" --ad f --window "$W/rec/f-type.mkv" --audio "$W/mix.wav"
ffmpeg -v error -y -i "$W/master.mp4" -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -color_range tv -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:a copy -movflags +faststart "$H/../ad-artfreq-fx.mp4"
