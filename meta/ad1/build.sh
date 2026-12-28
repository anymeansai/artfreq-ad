#!/bin/bash
# Ad 1 for Meta, from nothing to the finished film: about 5 minutes of filming, 40 of rendering (4 cores), 6 of putting together.
#   meta/ad1/build.sh <ArtFreqAdReel> <song 264.mp3> <keys 2531.wav> <work dir>
# 264.mp3   "Trap Beat 6", Arulo      https://assets.mixkit.co/music/264/264.mp3 (Mixkit's free licence: online ads are allowed; never in this repository)
# 2531.wav  "Typing on a laptop keyboard"   https://assets.mixkit.co/active_storage/sfx/2531/2531.wav (the same)
# Needs: xvfb, ffmpeg, python3 with bpy numpy scipy opencv-python-headless OpenImageIO pillow soundfile pyloudnorm
R=$(realpath "$1"); M=$(realpath "$2"); K=$(realpath "$3"); mkdir -p "$4"; W=$(realpath "$4"); cd "$(dirname "$0")/../.." || exit 1; A=meta/ad1; mkdir -p "$W/v"
ffmpeg -v error -y -ss 7.327 -t 42 -i "$M" -af "volume=-3dB,aresample=48000" -ar 48000 -ac 2 -c:a pcm_s24le "$W/song.wav" || exit 1        # the drop lies on beat 16
for t in a-type:3 a-smile:2 a-logo:2 a-end:1.5 a-cut:1.5; do n=${t%:*}
  xvfb-run -a -s "-screen 0 5000x3400x24" "$R" "$W/v" --takes demo --bpm 130 --scale ${t#*:} --song "$W/song.wav" --demo $A/$n.txt | grep -q "All checks passed" || { echo "$n failed"; exit 1; }; done
metal() { k=$(python3 $A/prep.py "$W/v" a-$1 $3 "$W/$1-mat.png") || exit 1; for w in base map; do python3 $A/plate.py "$W/p/$1" $w $2 "$W/$1-mat.png" $k 14 $4 || exit 1; done; }       # base: the metal, every sixth picture; map: where on the window every pixel is, every picture
metal type text 80 0-221; metal smile layers 300 222-341; metal logo image 400 329-442          # the mark is let go at picture 335
python3 $A/mix.py "$W/song.wav" "$W/v" "$K" "$W/mix.wav" || exit 1
for p in 0-150 151-300 301-450 451-580; do python3 $A/film.py "$W/v" "$W/p" "$W/part-$p.mkv" --frames $p & J+=($!); [ ${#J[@]} = 2 ] && { wait ${J[0]} || exit 1; J=("${J[@]:1}"); }; done; for j in ${J[@]}; do wait $j || exit 1; done
printf "file '%s'\n" "$W"/part-{0-150,151-300,301-450,451-580}.mkv > "$W/parts.txt"
ffmpeg -v error -y -f concat -safe 0 -i "$W/parts.txt" -i "$W/mix.wav" -map 0:v -map 1:a -c:v libx264 -preset slow -crf 16 -profile:v high -pix_fmt yuv420p -color_range tv -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:a aac -b:a 320k -movflags +faststart -shortest "$W/ad1.mp4"
