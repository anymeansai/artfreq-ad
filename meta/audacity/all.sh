#!/bin/bash
# the four films of the spectrogram: OUT=<takes dir> WAVS=<dir of open-tag.wav ... from meta/mix_h.py --beats> all.sh      3 minutes; the machine must not be busy, Audacity plays in real time
f="$(cd "$(dirname "$0")" && pwd)/film.sh"; s=$(realpath "${WAVS:?}"); one="Range=52 Gain=29"; two="Range=60 Gain=33"; set -e
SPEC=$one bash "$f" aud-open-tag "$s/open-tag.wav"; SPEC=$one bash "$f" aud-open-face "$s/open-face.wav"; SPEC=$two bash "$f" aud-end-tag "$s/end-tag.wav" "$s/end-cut.wav"; SPEC=$one bash "$f" aud-end-face "$s/end-face.wav"
