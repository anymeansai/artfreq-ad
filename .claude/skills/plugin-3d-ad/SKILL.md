---
name: plugin-3d-ad
description: Make a 3D product video (Reels, TikTok, Shorts) for an AnyMeans plug-in, in the style of iZotope Ozone ads, with the plug-in's real window, real sound and licensed music. Use when asked for a new ad, a cutdown, new words or a new scene for ArtFreq, ArtFreq FX, LufsMaxx, Creme or Vocalyst, or when changing Ad E (the hand), Ad F (the face in the song), Ad G (the demo: no 3D, a pointer using the real window) Ad H (the two paid ads for Meta: a producer tag or a face, added by ArtFreq and cut out by ArtFreq FX) or Ad I (the third one: a tiger in an EDM drop, feature by feature).
---

# 3D plug-in ads

Everything lives in `hero/` of the artfreq-ad repository. The finished ads show two ways of doing it:

| Ad | Length | Idea | Film code | Build |
|---|---|---|---|---|
| E `ad-artfreq-hookE.mp4` | 15 s, 13 shots | fast, cut to the beat | `scene/shots.py` | `build.sh` |
| E v2 `ad-artfreq-hookE-v2.mp4` | 15 s | the same film with plainer words | `comp.py --ad e2` | `build.sh` |
| F `ad-artfreq-fx.mp4` | 31 s, 7 shots | slow, shows what the plug-in does; ends in the real window, filmed | `scene/carve.py`, `adreel --takes f-type` | `build_f.sh` |
| G `ad-artfreq-demo.mp4` | 39 s, 10 shots | a demo: somebody uses the real window, and it is heard. No 3D, 8 minutes to build | `demo/g-*.txt`, `demo/plan_g.py` | `demo/build_g.sh` |
| H `ad-artfreq-meta-a/b/c.mp4` | 21 s, 7 shots | **the paid ad**: a hidden name, both plug-ins, half 3D and half real window, three openings to test | `meta/scene_h.py`, `meta/h-*.txt`, `meta/edit_h.py` | `meta/build_h.sh` |

## Look here before making anything

`hero/saved/README.md` lists what is finished and can be used again:

- **3D models**: `saved/models/*.blend` (the ArtFreq window, the ArtFreq FX window, the big scenes), pictures packed
  inside. In code: `scene/ui3d.py` (`Window`) and `scene/fx_window.py` (`FXWindow`).
- **Films without words**: `saved/*clean*.mp4`. A cutdown, new words or another language needs only these and
  `tools/comp.py` (`comp.py saved/clean.mp4 out.mp4 --ad e2`): 2 minutes, not hours.
  Ad F's film is in two halves; join them first, from the repo's root:
  `printf "file '%s'\n" $PWD/hero/saved/f-clean-{1,2}.mp4 > /tmp/l.txt; ffmpeg -f concat -safe 0 -i /tmp/l.txt -c copy f-clean.mp4`, then `comp.py f-clean.mp4 out.mp4 --ad f`.
- **Recordings and landscapes**: `f/passes.npz`, `saved/film.npz`, `saved/sound/`.

## What the owner wants

- Only the artfreq-ad repository may change. The plug-in repositories are for reading.
- Original pictures made by running the real plug-in. Real, licensed music, never synthesised.
- **A different song for every video** ("don't use the same song every time"); which one is up to you. Used so far, the first two by Diego Nava:
  "Rising Forest" (Ads E and F), "Talent in the Air" (Ad G). "21" by Arulo (Ad H), "Rising Forest" again for Ad I (the owner picked it). For a new ad offer three or four songs as clips that play in the chat, not as links, and ask what picture to use before building on one.
- Not rushed: style frames, then a rough cut, then the full render. Ask when a choice is really the owner's.
- **Say the render time before it starts** (frames x 25 s: 15 s of film = 3 h, 30 s = 5-6 h on 4 cores without a graphics card), show the rough cut
  before the full render, and first ask whether new words or a new cut of a saved film (minutes) would do.
- **No cover image.** They pick one from the video, so make sure several frames would work as one.
- **Never cut parts out of the plug-in's window and lay them out anew** (a bigger text box over a bigger canvas): "FAKE parts instead of the real plug-in".
  Show the whole window, or move the view in on it, like a screen recording.
- **No 3D pictures of a sound wave or spectrogram**: "nobody gives a single fuck about seeing a 3D render of a sound wave".
- **Show somebody using the plug-in**: the pointer, the click, the typing, the brush, the file dragged in. Most of the film, not a third.
- **Only real examples of what the plug-in can do** ("I don't want to false advertise"). See "Real, and labelled" below.
- **The camera stays still while something happens.** "Flying the camera all over the place, it's hard to see even what this
  plugin does." One slow move into a shot at most, then it stops.
- **A fix is a fix**: replace the parts they named, crossfade them in, leave the rest of the film alone.
- "Shows what the plug-in is actually doing" beats fast cutting. One idea per shot, 4 to 8 seconds each.

## Steps

1. **Set up** (10 min): `python3 -m venv` with `bpy numpy scipy opencv-python-headless OpenImageIO pillow soundfile`;
   build `tools/adreel` with CMake and Ninja (`ADREEL_ARTFREQ_DIR`, `ADREEL_JUCE_DIR`; JUCE at the version the plug-in uses).
   It runs under `xvfb-run -a -s "-screen 0 2400x1600x24"`.
2. **Music**: a new song each time (see above); `fetch_sounds.sh` gets the one for Ads E and F. The files must stay out of the repository (Mixkit's licence). Cut everything to the
   track's grid; "Rising Forest" is 124 BPM, 14.516 frames a beat, its drop at 46.453 s, key G sharp minor.
3. **Run the plug-in** with `tools/adreel` (its takes are explained at the top of `HeroTakes.h` and `CarveTakes.h`):
   windows at `--scale 8`, sound as WAV on the song's clock. Check that no take clips.
4. **Sound to 3D**: `tools/landscapes.py` (a song) or `tools/heights.py` (ArtFreq's own sines). What stands up in the
   picture must be read back from a recording. That is what makes these ads different: keep it true.
5. **Style frames**: a handful of frames at `--scale .4 --spp 6`. Look at every one of them before going on.
6. **Rough cut**: every third frame (`--frames 0-928:3 --scale .4 --spp 6 --no-blur`), then
   `comp.py --step 3 --size 540 --audio`. Have it reviewed, fix, and only then render.
7. **Render**: `--spp 9 --low 9`, about 25 s a frame on 4 cores (14 samples look the same and take 40% longer). Go from coarse to fine
   (`--frames 0-928:8,4-928:8,2-928:4,1-928:2`) into an EMPTY folder: mistakes show after an hour, not at the end. A pane of glass over a canvas doubles the time.
   Start it with `setsid nohup`; frames that exist are skipped.
   Fix a shot by deleting its frames.
8. **Finish**: `comp.py` (master), then H.264 at CRF 18. Check length, loudness, black or frozen frames.
9. **Save**: film without words, models, recordings into `hero/saved/`, commit, push. The machine is wiped afterwards.

## A demo video (the quick way, no 3D)

When they ask to "show what it does", make this, not a 3D film. It lives in `demo/`; a new one is a new set of scripts and a new plan.

1. **Write what the hand does**, one script a scene (`demo/g-draw.txt`; the commands are explained at the top of
   `tools/adreel/DemoTakes.h`). Times are beats of the song. Film with `--takes demo --demo <script> --scale 1.5` to try, 2.7 to keep.
2. **Lay it out** in `demo/plan_g.py`: which take, which part of the window, from which beat. ArtFreq's window is 1120 points wide:
   whole it is too small for a phone, so show the canvas (824) or a close part (405 fills the frame).
3. **Look at it**: `edit.py plan.py takes out.mp4 --stills 100,200,300` before any full render.
4. **Mix** (`demo/mix_g.py`): the plug-in 4 to 8 dB under the song, and nothing done to its sound.

What worked: the drawing is heard within the first second; one action, then its result is held for a bar; the drawing is painted just ahead
of the playhead; a drag while it plays; a knob turned as the song builds; the pointer 2.3 times its size, moving off when it has finished.

What went wrong: a pointer left on a control covers it (park it on empty canvas, never where the end card goes). Every take ends with
"All checks passed" or it is not used: a drag once let go halfway at full size only. A brush of 4 or 14 px sounds the same.

## A paid ad (Meta)

What Ad H taught. Start from `meta/v3` (`build.sh`): the plug-ins filmed while they are used, and the same recordings on the screens of the 3D plug-ins.

- **What the owner asked for after five other tries**: three short 3D shots of the plug-in itself, macro to whole, and between them the real window being used. Not 3D sound waves ("nobody gives a single fuck"), not a film that is all 3D, not one with none, not a flat screenshot tilted in space
  ("looks like shit"), not a line of orange text as the opening ("looks fucking horrible").
- **Text and pictures belong on the plug-in's own screen**, in 3D too, never as 3D letters beside it.
- **The ending**: AnyMeans' own mark on ArtFreq (left), "AnyMeans" cut out on ArtFreq FX (right), both in 3D, and the camera goes back until they stand where the end card's windows are. The end card shows the brand, not the example text.
- **Showing what a dial does**: one dial a bar, turned up, the camera still, its name as the only word. Something must be on the canvas that this dial changes a lot (Contrast: a face; Density: big letters; Level: a full canvas; Depth: a word in the song), and the playhead must be on it while the dial turns, or nobody hears it.
- **To make a film longer, repeat bars of the song** that sound the same (compare them first) and put the new shots there: nothing else has to be rendered again.
- **When they name an earlier version, rebuild that one**: its song, words and timing to the picture. Change only what they named.
- **Sketch first.** One picture, eight simple panels with their words, five minutes, then wait for the owner's OK. Three stories were thrown away on Ad H; each would have cost a render.
- **Know the two products**: ArtFreq adds sound (text, drawings, images). ArtFreq FX does the same drawing but takes sound out of the song. Never let one look like the only one that can do something. The same word
  added by one and cut out by the other shows it without a lesson.
- **No stories with invented people** ("Sam's copy", "Kyle's copy": "fucking terrible").
- **The first picture has everything in it, and nothing that is not true**: the word whole and readable at picture 0, the beat already moving. "In this beat" over ArtFreq's own window was false advertising to the owner, because its canvas shows only
  ArtFreq: "if the beat was playing at the same time, you'd see it". So the ad opens on ArtFreq FX in Carve + Draw, whose canvas shows the beat and the drawing together. No other program's window, and no made-up one.
- **The window whole, then closer.** Start on the whole window, go closer when it plays. A close start cut the big letters off ("ext", half an H) in the first look at the product, and a test viewer scrolled on there.
- **Show somebody using it in both windows**: click, type, draw, drop, for most of the film. Every window is one real picture of it, whole or closer. **Never cut parts out of a window and arrange them again**: "FAKE parts instead of the real plug-in ... NO FALSE ADVERTISING".
- **Give the hand time**: about 10 pictures between a cut and the first click, a ring round the pointer that stays with it in a drag, a file carried in from the edge of the frame for a second.
- **The same word, font and picture in every shot**: the letters cut out were once in another font than the letters added, and the face in the spectrogram was not the one dragged in.
- **The safe area of a paid Reel is much smaller: x 66-1014, y 285-1248.** Meta's own words and button cover the rest. Draw the two lines into every contact sheet.
- **Letters cut into a song** are only readable when they are wide and low: the word over two full bars, 170 to 5000 Hz, Depth -80.
- **"Cuts it out of the beat" was read as "removes a producer tag"**, which ArtFreq FX does not do. Name what is cut: "cuts letters out of the beat". Try a doubtful caption on fresh readers who see only the pictures.
- **Two tracks in Audacity: solo the one that is heard**, or both play. Film it, and the plug-ins, with nothing else running: a busy machine once drew a stray stroke across a smiley. Look at every picture of a drawing take.
- **The drop has to get louder**, also above 500 Hz: big half-typed letters just before it are loud (-5 dB for that take).
- **Look at the three pictures before and after every cut**: a canvas that starts its next pass or redraws there looks like a stutter (`Film.HOLD`). Half letters of a repeating tag at the edge read as a typo.
- **Mix for phones**: 3 dB less bass under the limiter, the limiter at -2.5 dB (AAC adds a decibel). The picture's own sound may be 2 to 5 dB over the song between 400 Hz and 10 kHz; at 8 the face was the loudest thing in the ad. Typing sounds stay under a cut, or nobody hears it.
- **What moves in a window must be heard.** A playhead crossing a face with no sound is a false picture. It goes for the small windows on the end card too.
- **The end card they approved**: emblem and name; VST3 • AU; under it, on a line of its own, the emblems of the three systems (words on the same line: "sloppy as fuck"); the site; small under it "No subscription"; the two windows
  side by side; "ArtFreq is included with ArtFreq FX" ("ArtFreq Pro comes with both" was not liked).
- **Never promise** that something is inaudible, survives an upload, or protects a beat. Prices never, even in a paid ad.

What Ad I taught (`meta/t`, 62.7 s: one feature a shot, 8 to 12 beats each):

- **Ask about the picture first**, in one line and with a real frame of it in the plug-in: searching for animal pictures without a word looked like wasted time to the owner.
- **A camera that moves round a 3D window needs `up=True`** in `cam.py`, or the window rolls and the sketch does not show it. Look at three rendered pictures of a move before rendering all of it.
- **No four seconds without something new**, also in a slow ad: when the picture sits on the canvas, click through what else can be done with it.
- **Read the number under a knob in the finished take.** A pointer that misses the knob films a perfect shot of nothing.
- **Two takes after each other start as the last one ended**: same dials, same picture, same distance, or it looks like a glitch.

**The film tool**: `expect <text>` in a script fails the take if the text box does not say that. Film with it. Take a window at scale 2 (letters turn purple at 4), and only a close look at a text box at 4.

## Real, and labelled

- **At least a third of the film is the real window, filmed** (`tools/adreel --takes f-type`, laid in by `comp.py --window`): the plug-in
  running on the song you hear, someone's words typed into it, the result on its own canvas. It costs 2 minutes, not hours, and it is
  what people believe. Film it at `--scale 3`. Change its look with the plug-in's own controls, never in the edit.
- **Let the plug-in write the words.** `--takes f-words` types a caption into ArtFreq and cuts it out of the canvas
  (Space Grotesk Bold, 30 lines, 500 to 2500 Hz, 8 bars: sharp and readable); `comp.py` lays it down (`lit`).
- **3D shots carry a small "3D render"**: the plug-ins have no 3D view.
- **The sound is what the plug-in put out.** Level, room and gentle EQ are fine, tuning or doubling its notes is not.
- **Look for the plug-in's own label under the canvas in every capture: it must say "Your track".** "Stand-in song" is made-up noise the plug-in
  shows until it has heard a pass; it once ended up in a finished film. The window must be painted once and stay open 2.5 s before the song starts.
- **Two pictures of the same thing at different sizes must not dissolve into each other** (two faces at once). Fade out to the bare ground and in again, the middle on a beat.
- **Never leave a black hole where a picture was.** "a black hole where the face was. Looks like shit." Use Carve + Draw for pictures. Carved words are fine when the shot is about cutting.
- ArtFreq FX writing words over a song: Level -8 dB and 320 lines are readable and still musical. At -4.5 dB the highs get 9 dB louder and hurt.

## Words: it must not sound like AI

The owner's own test, about a line that failed ("Up is pitch, across is time."): "sounds so ai". What gives it away, and what to do:

- **Say it the way you would tell another producer in the room**: one whole, plain sentence about what is on screen now.
  Good: "We put a face in this song", "You can drop in a picture too".
- **Never explain the picture.** These failed, in capitals: "It mutes the song where the face is", "This is how it looks in the plug-in".
  If a shot needs a sentence to be understood, change the shot. From the moment the real window is on screen, write nothing on top.
- **No slogans**: nothing you could put on a T-shirt, no mirrored pairs ("up is this, across is that"), no "not X, it's Y",
  no rule of three, no two-word commands ("Draw it."), no question that answers itself, no "becomes", "meets", "unlock".
- **No full stops** at the end of captions, and never several captions in a row with the same shape or length.
- **Leave shots empty.** If the picture says it, write nothing.
- **No small print under a caption**, nothing about editions ("ArtFreq FX comes with ArtFreq Pro" failed: "sounds so ai"), and **never a price**.
- **The end card is three things**: the name, `VST3 • AU` (never "plug-in"), anymeansaudio.com. No tagline.
- During a video, "instrument" for ArtFreq and "effect" for ArtFreq FX are fine where they tell the two apart.
- The company says "we", never "I".
- Read all captions aloud in one go, then show them to someone who has not seen the film. Never write "no AI was used".

And the picture must not look like AI either: a neutral dark studio instead of purple haze, little glow, the real flat window
shown plainly before it turns into 3D, every label on it readable, hard cuts for words, an end card that stands still.

## Rules that came from mistakes

- **Words position**: x 80, y 290 to 530, two short lines, on screen 2 s or longer, and nothing bright moves behind them.
  Everything that matters stays inside x 80 to 950, y 270 to 1536: the apps cover the rest. It must work with no sound.
- **Say only what is true**: no prices, no user counts, no speed claims. Write down
  in the README what is real and what is styling. Plain words, no em dashes.
- **The first frame** must already be the most striking picture, whole, not half out of the frame.
- **Unlit lamps and glass** catch the studio lights and look lit: make them matte.
- **A depth picture ends in a wall.** Round the edges, and close gaps (lips, eyelids) before it goes to the plug-in.
- **Low frequencies** need a longer look (FFT 8192) or neighbouring lines melt into steps.
- **Paint in ArtFreq** always runs from 20 Hz to 20 kHz, whatever range the canvas shows.
- **The key moment stays whole in the frame**: solve the camera for it (project the corners with `world_to_camera_view`),
  so that the subject and the lit button that names the mode are both in view while the thing happens.
- **Cross-fading a flat picture into 3D goes muddy.** Wipe it from the left instead, the way the playhead moves.
- **A black surface under glowing lines must be matte**, or a passing light shows up as grey shards.
- **Never render into a folder that already has frames**: they are skipped, and old ones end up in the film. Use `mkdir` without `-p`.
- **Shots without words** are good for two seconds, not for four, unless something new happens in them.
- **Nothing may switch on in one frame** unless the cut or the beat hides it (floors, sheets, lamps). Look at consecutive frames.
- **Loudness**: -14 LUFS, true peak below -1 dBTP. The plug-in's own sound must be heard: duck the music under it.
- **GitHub** refuses files over 100 MB. Never commit the music.
