---
name: plugin-3d-ad
description: Make a 3D product video (Reels, TikTok, Shorts) for an AnyMeans plug-in, in the style of iZotope Ozone ads, with the plug-in's real window, real sound and licensed music. Use when asked for a new ad, a cutdown, new words or a new scene for ArtFreq, ArtFreq FX, LufsMaxx, Creme or Vocalyst, or when changing Ad E (the hand) or Ad F (the face in the song).
---

# 3D plug-in ads

Everything lives in `hero/` of the artfreq-ad repository. Two finished ads show the two ways of doing it:

| Ad | Length | Idea | Film code | Build |
|---|---|---|---|---|
| E `ad-artfreq-hookE.mp4` | 15 s, 13 shots | fast, cut to the beat | `scene/shots.py` | `build.sh` |
| F `ad-artfreq-fx.mp4` | 31 s, 3 takes | slow, shows what the plug-in does | `scene/carve.py` | `build_f.sh` |

## Look here before making anything

`hero/saved/README.md` lists what is finished and can be used again:

- **3D models**: `saved/models/*.blend` (the ArtFreq window, the ArtFreq FX window, the big scenes), pictures packed
  inside. In code: `scene/ui3d.py` (`Window`) and `scene/fx_window.py` (`FXWindow`).
- **Films without words**: `saved/*clean*.mp4`. A cutdown, new words or another language needs only these and
  `tools/comp.py`: minutes, not hours.
- **Recordings and landscapes**: `f/passes.npz`, `saved/film.npz`, `saved/sound/`.

## What the owner wants

- Only the artfreq-ad repository may change. The plug-in repositories are for reading.
- Original pictures made by running the real plug-in. Real, licensed music, never synthesised.
- Not rushed: style frames, then a rough cut, then the full render. Ask when a choice is really the owner's.
- **No cover image.** They pick one from the video, so make sure several frames would work as one.
- "Shows what the plug-in is actually doing" beats fast cutting. One idea per shot, 4 to 8 seconds each.

## Steps

1. **Set up** (10 min): `python3 -m venv` with `bpy numpy scipy opencv-python-headless OpenImageIO pillow soundfile`;
   build `tools/adreel` with CMake and Ninja (`ADREEL_ARTFREQ_DIR`, `ADREEL_JUCE_DIR`; JUCE at the version the plug-in uses).
   It runs under `xvfb-run -a -s "-screen 0 2400x1600x24"`.
2. **Music**: `fetch_sounds.sh`. The files must stay out of the repository (Mixkit's licence). Cut everything to the
   track's grid; "Rising Forest" is 124 BPM, 14.516 frames a beat, its drop at 46.453 s, key G sharp minor.
3. **Run the plug-in** with `tools/adreel` (its takes are explained at the top of `HeroTakes.h` and `CarveTakes.h`):
   windows at `--scale 8`, sound as WAV on the song's clock. Check that no take clips.
4. **Sound to 3D**: `tools/landscapes.py` (a song) or `tools/heights.py` (ArtFreq's own sines). What stands up in the
   picture must be read back from a recording. That is what makes these ads different: keep it true.
5. **Style frames**: a handful of frames at `--scale .4 --spp 6`. Look at every one of them before going on.
6. **Rough cut**: every third frame (`--frames 0-928:3 --scale .4 --spp 6 --no-blur`), then
   `comp.py --step 3 --size 540 --audio`. Have it reviewed, fix, and only then render.
7. **Render**: `--spp 14`, 15 to 35 s a frame on 4 cores. Start it with `setsid nohup`; frames that exist are skipped.
   Fix a shot by deleting its frames.
8. **Finish**: `comp.py` (master), then H.264 at CRF 18. Check length, loudness, black or frozen frames.
9. **Save**: film without words, models, recordings into `hero/saved/`, commit, push. The machine is wiped afterwards.

## Rules that came from mistakes

- **Words** sit at x 80, y 290 to 530, two short lines, on screen 1.5 s or longer, and nothing bright moves behind them.
  Everything that matters stays inside x 80 to 950, y 270 to 1536: the apps cover the rest. It must work with no sound.
- **Say only what is true**: no prices, no user counts, no speed claims. ArtFreq FX comes only with ArtFreq Pro. Write down
  in the README what is real and what is styling. Plain words, no em dashes.
- **The first frame** must already be the most striking picture, whole, not half out of the frame.
- **Unlit lamps and glass** catch the studio lights and look lit: make them matte.
- **A depth picture ends in a wall.** Round the edges, and close gaps (lips, eyelids) before it goes to the plug-in.
- **Low frequencies** need a longer look (FFT 8192) or neighbouring lines melt into steps.
- **Paint in ArtFreq** always runs from 20 Hz to 20 kHz, whatever range the canvas shows.
- **Nothing may switch on in one frame** unless the cut or the beat hides it (floors, sheets, lamps). Look at consecutive frames.
- **Loudness**: -14 LUFS, true peak below -1 dBTP. The plug-in's own sound must be heard: duck the music under it.
- **GitHub** refuses files over 100 MB. Never commit the music.
