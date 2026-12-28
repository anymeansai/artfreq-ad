# Saved from making the 3D ads, so that nobody has to make it again

## From Ad E (the hand)

| File | What it is | Took |
|---|---|---|
| `models/artfreq-window.blend` | **The plug-in's window in 3D (Blender 5).** Plates, keys, knobs, glass and canvas are separate objects, grouped in layers, pictures packed inside. For any future video: add a camera and lights, and put any picture on the canvas (material `screen`, image node `picture`). True to version 1.1.2: if the look changes, run `tools/save_models.py` on new captures | a day |
| `models/artfreq-drop.blend` | The whole scene of the drop: the window apart, the hand, camera, lights and studio | |
| `clean.mp4` | The finished, graded film with no words and no sound, 1080x1920: put other words on it, crop it, cut it down | 3.5 h of rendering |
| `film.npz` | The moving hand as ArtFreq played it: 149 frames x 160 sine waves x 960 moments (`scene/shots.py --film`) | 149 recordings |
| `hand-pictures.zip` | The 149 pictures ArtFreq played | |
| `sound/*.flac` | ArtFreq alone: the painted line at 16, 32, 128 and 512 lines, and the finished drawing (`tools/mix.py` reads them as WAV in one folder) | |
| `window/` | The plug-in's window (1.1.2) at 8 times its size, in five states, and where every part of it is | |

## From Ad F (the face in the song)

| File | What it is | Took |
|---|---|---|
| `models/artfreq-fx-window.blend` | **ArtFreq FX's window in 3D**, like the ArtFreq one: plates, keys, glass and canvas as separate objects, pictures packed inside, in Carve + Draw (the Carve parts are in it too, switched off). True to version 1.1.2: run `tools/save_models_f.py` on new captures if the look changes | |
| `models/artfreq-fx-song.blend` | The whole scene: the song as a landscape with the face in it, the window, camera and lights | |
| `models/sleeping-face.blend` | The face, eyes closed (MakeHuman's head, CC0) | |
| `f-clean-1.mp4`, `f-clean-2.mp4` | The finished, graded film with no words and no sound, 1080x1920, in two halves (GitHub's limit is 100 MB a file) | 5.4 h of rendering |
| `window/f-type.mp4` | **ArtFreq FX's real window at work, filmed**: the face in the song, + Text, YOUR NAME HERE typed and played. 2160x1320, 13 s, no sound; its first picture is the ad's picture 540. `comp.py --window` lays it into the film | 2 min |
| `../assets/words/` | The captions made with ArtFreq, cut out of its canvas | |
| `../f/passes.npz` | The landscapes: how loud each of 160 frequencies was at 960 moments of a 2-bar pass, for the song, the carve, the face in the gap (`drop`: on beat 32), the face alone and the painted line | |
| `sound/f-line.flac`, `sound/f-face.flac` | ArtFreq alone, playing the painted line and the face | |
| `../assets/tex/` | Both windows' pictures at 8 times their size, and the two face pictures (`pic-*.png`) | |

The song after ArtFreq FX is not here, because the song's licence does not allow passing it on. `build_f.sh` makes it again in a minute.

## From Ad H (the two paid ads)

| File | What it is |
|---|---|
| `models/tag-in-the-beat.blend` | The beat as a landscape with PROD BY YOU standing in it, camera and light as at picture 24. `python meta/scene_h.py hero/saved/h-land.npz x open --frames 24 --save y.blend` makes one of any moment |
| `models/tag-cut-out.blend` | The beat after ArtFreq FX: the same tag as holes, at picture 470 (`holes`) |
| `models/face-awake.blend` | The face with its eyes open, made of ArtFreq's own 202 lines |
| `h-land.npz` | The recordings read back as heights: the beat with the tag at the start and on the drop, the cut beat, the face. All that `meta/scene_h.py` needs |
| `h-clean-tag.mp4`, `h-clean-face.mp4` | The finished, graded films with no words and no sound, 1080x1920: put other words on them. The second ends at picture 319, from there they are the same |
| `../../meta/face.png` | The face ArtFreq plays, eyes open (MakeHuman's head, CC0) |

## Not here

The 3D frames themselves (EXR) are not here: the films without words replace them for everything except a new
colour grade, and `build.sh` and `build_f.sh` can render them again. The music and effects are not here because their licence does
not allow passing the files on: `fetch_sounds.sh` gets them.

## The 3D shots of the paid ads (Ad H, `meta/v3`)

`h3-3d-tag.mp4` and `h3-3d-face.mp4`: the plug-ins as 3D objects with their real recordings on the screen, no words, no sound, 30 pictures a second.

- `tag`: 0-66 ArtFreq FX with the beat and PROD BY YOU, 67-119 ArtFreq with the face, 120-172 ArtFreq FX with the letters cut out.
- `face`: 0-66 ArtFreq FX with the beat and the face, 67-119 ArtFreq with PROD BY YOU.
- `h3-3d-anymeans.mp4`: 0-53 ArtFreq with the AM mark, 54-103 ArtFreq FX with AnyMeans cut out, back to both plug-ins side by side.
- `h3-3d-dials.mp4`: 0-52 ArtFreq's Density dial turned up under HEY, 53-105 ArtFreq FX's Depth turned to -80 dB. The camera stands still.

From Ad I (`meta/t`), the same way, all in one file each:

- `t-3d-tiger.mp4`: 0-116 ArtFreq FX with the tiger in the drop, 117-232 ArtFreq's Density dial turned up under the tiger, 233-320 the Level dial under WAIT FOR IT.
- `t-3d-cuts.mp4`: 0-115 ArtFreq FX with three strokes cut out of the song, 116-231 Depth turned to -80 dB with DEEPER, 232-318 ArtFreq with the AM mark.

Another text or picture on the same shots: film a new take, render the plates once with `meta/v3/plate.py` (about 15 minutes), then `meta/v3/film3d.py` lays any take on them in a minute.
