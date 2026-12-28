#!/bin/bash
# build.sh <ArtFreqAdReel> <song.wav, see ../build_h.sh> <2531.wav> <work dir> [ad: tag face]     about 40 minutes on 4 cores
set -e; cd "$(dirname "$0")/../.."; A=$1 G=$(realpath "$2") K=$(realpath "$3"); mkdir -p "$4"; W=$(realpath "$4"); shift 4; mkdir -p $W/v $W/p
film() { xvfb-run -a -s "-screen 0 5000x3400x24" "$A" $W/v --takes demo --bpm 135 --scale $1 --song "$G" --demo $2 | tail -1 | grep "All checks passed"; }
for t in o-tag o-face c-tag; do film 4 meta/v3/$t.txt; done; for t in d-tag d-face e-logo; do film 4.4 meta/v3/$t.txt; done; film 4.5 meta/v3/e-name.txt; film 1.5 meta/v3/e-card.txt; film 2.5 meta/v3/k-contrast.txt; film 2.5 meta/v3/k-level.txt; film 3.3 meta/v3/k-density.txt; film 3 meta/v3/k-depth.txt; for t in meta/v3/j-pics.txt meta/v3/j-face.txt meta/v3/j-play.txt meta/i-tag.txt meta/i-cut.txt; do film 3 $t; done
plate() { SCALE=$4 THREADS=2 python3 meta/v3/plate.py $W/p $1 $2 $3 all meta/v3/af-mat.png .583 ${5:-.55} .833; }          # density 320, contrast 45 (.55) or 55 (.717), level -6
(plate open base 14 .75; plate open map 1 1; plate holes base 14 .75) & (plate drop base 14 .75; plate drop map 1 1; plate holes map 1 1) & wait; plate dropt base 14 .75 .717 & plate dropt map 1 1 .717 & wait
(plate logo base 14 .75; plate endr map 1 1; plate endl base 14 .75) & (plate logo map 1 1; plate endr base 14 .75; plate endl map 1 1) & wait
python3 meta/v3/turn.py $W/v k-density 320 53 .083 $W/turn.json          # the dials: a still camera, one plate each, and the Density dial once for every picture it is turned in
still() { SCALE=$3 THREADS=2 python3 meta/v3/plate.py $W/p $1 $2 $4 0 meta/v3/af-mat.png ${5:-.583} .55 .833; }
(still dens base .75 14 $W/turn.json; still dens map 1 1) & (still depth base .75 14; still depth map 1 1) & wait
printf '%s\n' 267-319 320-372 373-426 427-439 440-453 454-466 467-479 | xargs -P 4 -I{} python3 meta/v3/edit.py $W/v $W/p $W/part-dial-{}.mp4 --dials --frames {}
python3 meta/v3/mix.py "$G" $W/v "$K" $W
for a in ${@:-tag face}; do R="0-33 34-66 67-159 160-186 187-212 213-319 320-426 427-453 454-479 480-532 533-559 560-586 587-613 614-645 646-746"
  printf '%s\n' $R | xargs -P 4 -I{} python3 meta/v3/edit.py $W/v $W/p $W/part-$a-{}.mp4 --ad $a --frames {}
  for r in $R; do [ $r = 480-532 ] && for d in 267-319 320-372 373-426 427-439 440-453 454-466 467-479; do echo "file '$W/part-dial-$d.mp4'"; done; echo "file '$W/part-$a-$r.mp4'"; done > $W/parts-$a.txt
  ffmpeg -v error -y -f concat -safe 0 -i $W/parts-$a.txt -i $W/mix-$a.wav -c:v libx264 -preset medium -crf 18 -profile:v high -pix_fmt yuv420p -colorspace bt709 -color_trc bt709 -color_primaries bt709 -c:a aac -b:a 320k -movflags +faststart ad-artfreq-meta-$a.mp4
done
