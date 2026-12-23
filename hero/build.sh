#!/bin/bash
# build.sh <work dir> <ArtFreqAdReel binary>: Ad E from nothing. Python: bpy 5.3 numpy scipy opencv OpenImageIO pillow.
# Rendering takes hours on a small machine; the renderer skips frames that are already there.
set -e; W=$(realpath "$1"); BIN=$(realpath "$2"); H=$(cd "$(dirname "$0")" && pwd); reel() { xvfb-run -a -s "-screen 0 2400x1600x24" "$BIN" "$@"; }
mkdir -p "$W"/{mh,takes/e-pic,pictures,art,render}

# 1. the hand to pose: MakeHuman's mesh and rig (CC0)
M=https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data
[ -e "$W/mh/base.obj" ] || { curl -fsS -o "$W/mh/base.obj" $M/3dobjs/base.obj; curl -fsS -o "$W/mh/default.mhskel" $M/rigs/default.mhskel; curl -fsS -o "$W/mh/default_weights.mhw" $M/rigs/default_weights.mhw; }

# 2. the real window, with the finished drawing on its canvas, as textures
python3 "$H/tools/hand_film.py" "$W/mh" "$W/takes/e-pic" still
reel "$W/takes" --takes e-states,e-emblem --scale 8
python3 "$H/tools/make_finish.py"; python3 "$H/tools/prep_tex.py" "$W/takes"; cp "$W/takes/e-emblem.png" "$H/assets/img/artfreq-emblem.png"

# 3. the hand: one picture a frame, each one played by ArtFreq, and the height of every line read back from the sound
python3 "$H/tools/hand_film.py" "$W/mh" "$W/pictures"
python3 "$H/tools/sheet_tex.py" "$W/pictures/f0218.png"
mkdir -p "$W/play"; ln -sfn "$W/pictures" "$W/play/e-pic"; reel "$W/play" --takes e-play --scale 1
python3 "$H/tools/film_heights.py" "$W/film.npz" "$W/pictures" "$W"/play/e-play-f*.wav

# 4. what ArtFreq sounds like: the line at four densities, the finished drawing at two bars
python3 "$H/tools/sound_pictures.py" "$W/mh" "$W/art"
for d in 16 32 128 512; do reel "$W/art/line" --takes e-play --scale 1 --place 0,1,20,10962.5,$d,3,20,10962.5; mv "$W/art/line/e-play-line.wav" "$W/art/line$d.wav"; done
reel "$W/art/final" --takes e-play --scale 1 --place 0,1,20,10962.5,256,3,20,10962.5; mv "$W/art/final/e-play-final.wav" "$W/art/final.wav"
[ -e "$W/sounds/track.mp3" ] || sh "$H/fetch_sounds.sh" "$W/sounds"
python3 "$H/tools/mix.py" "$W/sounds/track.mp3" "$W/sounds" "$W/art" "$W/mix.wav"

# 5. the film
python3 "$H/scene/shots.py" --film "$W/film.npz" --out "$W/render" --spp 14
python3 "$H/tools/comp.py" "$W/render" "$W/master.mp4" --audio "$W/mix.wav"
ffmpeg -v error -y -i "$W/master.mp4" -c:v libx264 -preset slow -crf 18 -profile:v high -pix_fmt yuv420p -color_range tv -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:a copy -movflags +faststart "$H/../ad-artfreq-hookE.mp4"
ffmpeg -v error -y -i "$H/../ad-artfreq-hookE.mp4" -vf "select=eq(n\,294)" -frames:v 1 -q:v 2 "$H/../ad-artfreq-hookE-cover.jpg"
