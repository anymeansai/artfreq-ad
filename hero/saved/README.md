# Saved from making Ad E, so that nobody has to make it again

| File | What it is | Took |
|---|---|---|
| `clean.mp4` | The finished, graded film with no words and no sound, 1080x1920: put other words on it, crop it, cut it down | 3.5 h of rendering |
| `film.npz` | The moving hand as ArtFreq played it: 149 frames x 160 sine waves x 960 moments (`scene/shots.py --film`) | 149 recordings |
| `hand-pictures.zip` | The 149 pictures ArtFreq played | |
| `sound/*.flac` | ArtFreq alone: the painted line at 16, 32, 128 and 512 lines, and the finished drawing (`tools/mix.py` reads them as WAV in one folder) | |
| `window/` | The plug-in's window (1.1.2) at 8 times its size, in five states, and where every part of it is | |

The 3D frames themselves (EXR, 300 MB) are not here: `clean.mp4` replaces them for everything except a new
colour grade, and `build.sh` can render them again. The music and effects are not here because their licence does
not allow passing the files on: `fetch_sounds.sh` gets them.
