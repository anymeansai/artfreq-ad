#!/bin/sh
# fetch_sounds.sh <dir>: the track and the effects, from Mixkit (see sounds.md)
set -e; mkdir -p "$1"; cd "$1"; U=https://assets.mixkit.co/active_storage
curl -fsS -o track.mp3 https://assets.mixkit.co/music/471/471.mp3
for i in 169 563 677 790 1489 1492 2582 2585 2636 2858; do curl -fsS "$U/sfx/$i/$i.wav" | ffmpeg -v error -y -i - -ar 48000 -ac 2 -c:a pcm_f32le $i.wav; done
curl -fsS "$U/sfx/1143/1143-preview.mp3" | ffmpeg -v error -y -i - -ar 48000 -ac 2 -c:a pcm_f32le 1143.wav
