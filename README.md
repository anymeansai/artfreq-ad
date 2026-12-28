# artfreq-ad

One paid ad for ArtFreq (AnyMeans Audio): `ad-artfreq-hookA.mp4`, vertical 1080 x 1920, 28 s, for
Reels and TikTok. Composed with [HyperFrames](https://www.npmjs.com/package/hyperframes).

Every picture of the plug-in in it, and every sound except one drum loop, is the plug-in's own
output: nothing of the GUI or of a spectrogram is drawn, mocked up or generated.

## What is in the ad

| Time | Section | On screen | Sound |
| --- | --- | --- | --- |
| 0 - 3 s | Hook | "This sound is a picture." over ArtFreq's live view: HEAR / THIS, whole on the first picture and written again as it sounds; then the window | those words, played by ArtFreq |
| 3 - 10 s | Proof | "Type it. Draw it. Drop in a picture. Hear it.": ART / FREQ typed, a star brushed, a picture dropped into the whole window (its thumbnail shows in the Image panel) and dragged out, each cut to its live view | each drawing, played by ArtFreq, over a drum loop |
| 10 - 20 s | Depth | "Or carve it into audio you already have.": ArtFreq FX on a loop. Each 4 s pass: the loop as it is, then YOUR / NAME: Carve + Draw, then Carve, then Carve + Draw | the loop through ArtFreq FX |
| 20 - 25 s | Product | "ArtFreq", "VST3 + AU · Mac + Windows" (and a small "ArtFreq FX comes with ArtFreq Pro"); no prices | the loop carries on |
| 25 - 28 s | End card | AnyMeans Audio, "ArtFreq", "Draw in sound.", anymeansaudio.com | the loop ends its phrase, then the hook's words once more |

Two small labels are not in the brief's copy: the row "Dry / Carve + Draw / Carve" in the depth
section (the one that is true of the sound at that moment is lit) and "ArtFreq FX comes with
ArtFreq Pro" at 20 - 25 s. The ad shows no prices; the one amber accent is the website on the end card.

## Ad B: `ad-artfreq-hookB.mp4`, "Hidden in this beat" (Instagram Reel)

1080 x 1920, 16 s (8 bars at 120 BPM, so the Reel loops in time), made in `hookB/`. One take
filmed from ArtFreq FX is on screen at any moment, and the sound is that take's own output: the
plug-in repository's test loop, with the name or logo carved into it (Carve, Depth -80 dB).
`ad-artfreq-hookB-cover.jpg` is the frame to use as the Reel's cover.

| Time | On screen | Why it is there |
| --- | --- | --- |
| 0 - 2 s | "Hidden in this beat:" over the loop's live view; YOUR NAME carves itself into it | an open question the picture answers (curiosity gap), the beat from the first frame |
| 2 - 4 s | "Only a spectrogram shows it." over ArtFreq FX's window | the promise, and the product on screen |
| 4 - 8 s | "Type your name." (typed into the plug-in) / "Press play." (carved into the beat) | two steps: it looks easy because it is |
| 8 - 12 s | "Or drop in your logo." (a logo file dropped on the canvas and dragged out, then carved) | a second use, and the picture feature |
| 12 - 13.5 s | "Hide yours." | the call that answers the hook, addressed to the viewer |
| 13.5 - 16 s | AnyMeans Audio, "ArtFreq", "Draw in sound.", "anymeansaudio.com", "VST3 + AU · Mac + Windows", "ArtFreq FX comes with ArtFreq Pro" | one action, and what it runs on |

How it was made:

- `tools/adreel` films four takes of ArtFreq FX on one clock (`--takes b-type,b-hook,b-drop,b-logo
  --logo <png>`): the loop plays from two bars before the ad, and ad time t is the same picture,
  and the same place in the loop, in every take, so cutting between takes keeps the music going.
  b-hook carves the drawing b-type ends with (the typed name), b-logo the one b-drop ends with
  (the dropped logo, the AnyMeans mark cropped to its shape). Before the hook the loop passes
  through untouched (Depth 0 dB: the output equals the input, sample for sample).
- `python3 tools/cut_shots.py <takes> edit_hookB` and `python3 tools/mix_audio.py <takes> edit_hookB`
  cut the shots and the sound (`tools/edit_hookB.py` holds the numbers); `npm run render:hookB`.
- The carve changes the loop little to the ear: -0.9 LU over a bar, nothing below 300 Hz.
- No prices, no discounts, no reviews or user counts: nothing in the ad that is not shown real.

## Ad C: `ad-artfreq-hookC.mp4`, "This beat is talking" (Instagram Reel)

1080 x 1920, 16 s, made in `hookC/`. One take of ArtFreq FX (Carve + Draw, Depth -80 dB) on the
plug-in repository's test loop. The live view is turned on its side and fills the screen, so the
words the plug-in plays rise up it as they sound: there is no text layer until the end card.
`ad-artfreq-hookC-cover.jpg` is the cover.

| Time | On screen (drawn into the beat) | Sound |
| --- | --- | --- |
| 0 - 4 s | HEY / THIS / BEAT / IS / TALKING | each word, carved and drawn into the loop on the beat |
| 4 - 8 s | TYPE / ANYTHING / DRAW / IT | the same |
| 8 - 11 s | a brushed bolt, IN / ANY / TRACK | the same |
| 11 - 12.5 s | the view turns and shrinks into ArtFreq FX's window, TRACK still riding it | the loop |
| 12.5 - 16 s | AnyMeans Audio, "ArtFreq", "Draw in sound.", anymeansaudio.com, "VST3 + AU · Mac + Windows", "ArtFreq FX comes with ArtFreq Pro" | the loop |

- The words are three pictures (`tools/make_strips_hookC.py`) placed on the canvas as image
  objects (300 Hz - 12 kHz, one 2-bar pass each); the take swaps the drawing a few pictures before
  each pass (`--takes c-wf`). The last pass ends on the word "ArtFreq" the window then shows.
- The shot is the live view between 268 Hz and 13.4 kHz. The view scrolls by whole 256-sample
  columns (6, 6, 6, 7 a picture); the crop moves by the fraction not yet shown, so the scroll is
  steady. Nothing is drawn on it.
- `python3 tools/cut_shots.py <takes> edit_hookC`, `python3 tools/mix_audio.py <takes> edit_hookC`,
  `npm run render:hookC`.

## Ad D: `ad-artfreq-hookD.mp4`, "Resolve" (Reels / TikTok)

1080 x 1920, 16 s (8 bars at 120 BPM, so it loops in time), made in `hookD/`. The ArtFreq
instrument, not FX: one take of its real editor playing one drawing of a night sky (a ringed
planet, a moon over waves, a spiral galaxy in Outline mode, a comet, stars on the 16ths) over
4 bars, Repeat on, in its Live view. Density is turned up on the footer's own knob between the
pictures, so the same sky goes from 64 glowing lines to a solid picture at 1024.
`ad-artfreq-hookD-cover.jpg` is the cover.

| Time | On screen | Sound |
| --- | --- | --- |
| 0 - 1.5 s | the planet printing in as 64 lines; "An instrument / that plays pictures." | the planet's sines, a kick and a pickup |
| 1.5 - 3 s | moon and waves at 128 lines, then closer; "Each glowing line / is a sine wave." | the moon, half time, the stars' sparkle |
| 3 - 6.5 s | the galaxy at 256 ("Add more lines."), the comet at 512 ("More.") | the galaxy, the comet rising; four on the floor, a clap roll |
| 6.5 - 7 s | the real Density knob turned towards 1024 | silence (the drawing's empty last beat) |
| 7 - 11 s | "1024 LINES"; the same planet at 1024 lines printing in up close, pulling back; "Same planet. / 16× the lines."; moon and waves | the drop |
| 11 - 13 s | the galaxy at 1024, the window with its layer list of pictures; "Type it, draw it, / drop in a picture." | |
| 13 - 16 s | AnyMeans Audio, "ArtFreq", "Draw in sound.", "Get it at anymeansaudio.com", "Instrument · VST3 + AU · Mac + Windows" over the live view | the comet; then the planet alone, into the loop |

- The read-out ("ARTFREQ · 64 LINES", and the big "1024" at the drop) is the knob's own value at each picture, logged by the take
  (`d-orbit-density.json` -> `hookD/assets/data/hud.json`).
- `tools/make_pictures_hookD.py` draws the pictures (code, no photos, no faces). `tools/adreel`
  films `--takes d-orbit --scale 2` with three cameras at once: the live view's plot (newest
  3.3 s, 140 Hz - 12.4 kHz) at 14 px a point, part of the window at 4, the knob at 12.
- `python3 tools/cut_hookD.py <takes>` cuts the shots: crops of the cameras with Lanczos at
  sub-pixel boxes, the crop following the view's scroll by the column fraction it has not shown
  yet (it steps 6, 6, 6, 7 columns a picture), or holding still on what was just drawn.
- `python3 tools/mix_audio.py <takes> edit_hookD`: ArtFreq's output from the take, uncut, only its
  level ridden (the Outline galaxy +12 dB, as it plays much quieter; the stars' sparkle up in the
  first bars' gaps; the moon down and the drop up a little), and drums made from sines and noise
  (`DRUM_EVENTS`). `npm run render:hookD`.

## Ad E: `ad-artfreq-hookE.mp4`, "This line is a sound" (Reels / TikTok / Shorts)

A 15-second, 1080x1920 product film in 3D, cut to 124 BPM. The code is in `hero/`.

| Beats | Picture | Words |
|---|---|---|
| 0 to 3 | One painted line, from just above the glass, ringing like a plucked string | This line is a sound. |
| 3 to 5 | Density: every turn doubles the lines on the canvas | |
| 5 to 8 | The Brush key, and what it paints | Draw it. |
| 8 to 11 | Add image is pressed; hand.png lights up in the Layers list | Or add a picture. |
| 11 to 13 | The window comes apart: a hand, a line and a word on their own sheets of glass | It all becomes sound. |
| 13 to 14 | Play is pressed | |
| 14 to 15 | Silence, one line | |
| 15 to 23 | The drop. The drawing stands up out of the screen: a hand finishes the line, then opens, and the playhead passes through its fingers | This hand is a sound. |
| 23 to 31 | Everything slams back into the real window | ArtFreq. Draw in sound. |

What is real:

- **The window** is the plug-in's own editor (1.1.2), captured at 8x and split along its own seams. Every label,
  value and light on it is in the state shown. The metal, glass and depth are styling.
- **The hand is made of ArtFreq's sound.** For every frame a posed 3D hand is turned into a picture (near =
  bright), ArtFreq plays that picture, and each glowing line is one of its sine waves, standing as high as
  that wave is loud in the recording (`hero/tools/heights.py`). ArtFreq plays still pictures: the movement
  is 149 of them, one per frame.
  Three things there are styling: the painted line is drawn as one tube of light, the pointing fingertip is
  rounded off (a depth picture ends in a wall), and the ring that leaves the opening hand is flattened and lit.
- **You can hear it.** The first note is the painted line at 16 lines, a single sine. From the drop, ArtFreq plays the finished drawing once under the track, in time with
  the playhead: 2 bars at 124 BPM. A spectrogram of the ad shows the line and the hand.
- The music is "Rising Forest" by Diego Nava. Credits and what is not in this repository: `hero/sounds.md`.

`hero/build.sh <work dir> <ArtFreqAdReel>` makes all of it: the pictures, the recordings, the 3D and the mix.

## Ad E v2: `ad-artfreq-hookE-v2.mp4` (Reels / TikTok / Shorts)

Ad E's film and sound, untouched, with plainer words: "We drew this sound", "You can draw or add a picture", "This hand is
all sine waves", "Put a picture in your song". Made from `hero/saved/clean.mp4` with `comp.py --ad e2`.

## Ad F: `ad-artfreq-fx.mp4`, "We put a face in this song" (Reels / TikTok / Shorts)

The slow one: 31 seconds, 1080x1920, eight shots of four seconds. It shows what the plug-ins do. Same track, 124 BPM.

| Beats | Picture | Words |
|---|---|---|
| 0 to 8 | A song standing up as a landscape, with a sleeping face in it | We put a face in this song |
| 8 to 16 | ArtFreq: a brush paints a line, the playhead plays it | ArtFreq plays what you draw / VST3 • AU |
| 16 to 24 | face_depth.png falls onto the canvas and is played | You can drop in a picture too |
| 24 to 32 | ArtFreq FX, the plain window, a song running through it; then the picture stands up into hills | ArtFreq FX goes on your mix |
| 32 to 38 | The drop, in Carve + Draw: the face comes up out of the song behind the playhead. The camera stands still | (none) |
| 38 to 42 | A short fade, then ArtFreq FX's own window, filmed: the same face in the same song | (none) |
| 42 to 56 | Cut on the beat to a new text box in the same window: two lines are typed, and ArtFreq FX puts them into the song | YOUR NAME HERE, written by the plug-in |
| 56 to 64 | The window goes on running | ArtFreq, VST3 • AU, anymeansaudio.com |

What is real:

- **From beat 38 on it is the plug-in, filmed** (`tools/adreel --takes f-type`): ArtFreq FX 1.1.2's own editor on its own processor, with this song
  running through it. Nothing is drawn on the window; it is scaled down, given round corners and laid on a grey ground. The keys are scripted. On beat 42 the film
  jumps to a text box that is already there, pulled over the whole canvas, with Level and Density set for words and the face taken away: a user does that by hand first.
  The canvas is given the time it needs to measure its picture, which on a slow machine takes longer than the film.
- **The big orange captions were made with ArtFreq**: each line set as a text of its own, cut out of its canvas, which shows the
  sound it makes of them (`--takes f-words`, `hero/assets/words/`). A glow was added. ArtFreq has no caption tool; the small white lines are ordinary type.
- **The 3D shots are renders and say so** ("3D render", bottom left). The plug-ins have no 3D view. The windows in them are the plug-ins' own
  editors, captured at 8x; metal, glass, depth, and the bar with the modes standing up are styling.
- **The landscapes are recordings.** Every hill is how loud one frequency was at one moment of what the plug-in put out
  (`hero/tools/landscapes.py`). In the 3D shots they fill up behind the playhead; the real canvas shows the whole last pass at once. ArtFreq's own face is levelled with one smooth curve over frequency, so that the high
  half stands as tall as the low half.
- **The face and the words in the song are ArtFreq FX's work.** The song went through the plug-in in Carve + Draw (Depth -80 dB), and what
  you hear from beat 24 on is that recording. The song goes in 7.5 dB down, so that the plug-in has room. Nothing is cut out or drawn in afterwards: the mix
  rides the level, lifts everything above 300 Hz by 3.5 dB (beats 0 to 8 and 32 to 64), takes 2 dB off the top before the drop, and adds the impacts, clicks and key ticks.
- **The line and the face alone** (beats 8 to 24) are ArtFreq's own output, with the song quiet underneath. They are levelled and given some room, and
  the face's lowest and highest tones are turned down.
- Styling: the falling sheet with the picture and its file name on it, the extra light on the face, the light under the painted line, the impacts and whooshes.
- The face is MakeHuman's base head (CC0), nobody real. The music is "Rising Forest" by Diego Nava (`hero/sounds.md`).

`hero/build_f.sh <work dir> <ArtFreqAdReel>` makes all of it. What can be used again (3D models of both windows, the film
without words, the recordings) is in `hero/saved/`. How to make the next one: `.claude/skills/plugin-3d-ad/SKILL.md`.

## Ad G: `ad-artfreq-demo.mp4`, the demo (Reels / TikTok / Shorts)

1080 x 1920, 39.3 s (20 bars at 122 BPM), no 3D: the real windows, used by hand, and what comes out of them. Everything is in `demo/`.

| Beats | On screen | Sound |
| --- | --- | --- |
| 0 - 12 | "ArtFreq plays what you draw": a smiley is painted just ahead of the playhead, then loops | the song's drums, and the smiley |
| 12 - 28 | Add Text, WOW typed, then dragged up and down while it plays | its pitch goes with the hand |
| 28 - 40 | "You can drop in a picture too": a moth, pulled large by its corners | the moth, at 72 lines |
| 40 - 48 | Density turned up from 72 to about 700 lines | the moth fills in as the song opens up |
| 48 - 60 | "ArtFreq FX goes on your mix": the same smiley painted into the song's own picture (Carve + Draw) | the song, through ArtFreq FX |
| 60 - 72 | Live: the song scrolls by with the smiley in it | the same |
| 72 - 80 | ArtFreq, VST3 • AU, anymeansaudio.com | the same |

- **Real**: every picture of the windows, every move in them and every sound of ArtFreq. `ArtFreqAdReel --takes demo` plays a script
  (`demo/g-*.txt`) of mouse events, keys and a dropped file through the plug-in's own window on the song's clock.
  From beat 48 the sound is the output of ArtFreq FX with the song at its input.
- **Added in the edit** (`demo/edit.py`): the pointer (a window never contains it; it is drawn where the events were, enlarged),
  the thumbnail of the file being carried, the crop, the words and the end card. The words are ArtFreq's own pictures of them.
- **Not as the plug-in opens**: the analyser's ceiling is -20 dB, so quiet drawings show brightly, and tooltips are held back.
  Settings are at the top of each script. The Live picture from beat 64 is from a second run with Live switched on earlier, so that it is full.
- **Music**: "Talent in the Air", Diego Nava, Mixkit (free licence: social media and online ads, not TV, radio or games). Not in this repository.
- Build: `demo/build_g.sh <ArtFreqAdReel> <473.mp3> <work dir>`, about 8 minutes on 4 cores.

## Ad H: `ad-artfreq-meta-tag.mp4` and `ad-artfreq-meta-face.mp4` (paid ads for Meta: Reels, Stories, feed)

1080 x 1920, 32 s (18 bars at 135 BPM), two ads to test against each other. The owner asked for exactly this: the timing, song, words and end card of the first version (commit 7927ab2), with the plug-ins really being used and the plug-ins as 3D objects in place of 3D sound waves. Everything is in `meta/v3`.

| Pictures | `tag` | `face` | Picture |
| --- | --- | --- | --- |
| 0 - 66 | "We hid a producer tag in this beat" | "We hid a face in this beat" | 3D ArtFreq FX, the beat and the tag or face on its screen |
| 67 - 159 | "ArtFreq adds it to the beat": Add Text clicked, PROD BY YOU typed, two corners pulled | the image carried in, dropped, pulled large | the real window |
| 160 - 212 | the face, from its eye to the whole | the tag, from two letters to the whole | 3D ArtFreq |
| 213 - 319 | "It adds drawings and images too": HEY typed, a smiley drawn, the image dropped in | "It adds text and drawings too", the same | the real window |
| 320 - 426 | "ArtFreq FX cuts it out of the beat": Carve clicked, + Text clicked, the tag typed | the same | the real window |
| 427 - 479 | the letters cut out of the beat | the same | 3D ArtFreq FX |
| dials, 7.1 s | "Contrast", "Density", "Level", "Depth": each is turned up for one bar | the same | Contrast and Level by hand in the real window, Density and Depth on the 3D plug-ins |
| 480 - 532 | "Add with ArtFreq", "Cut out with ArtFreq FX" | the same | both real windows, playing |
| 533 - 586 | AnyMeans' AM mark, from the A to the whole | the same | 3D ArtFreq |
| 587 - 639 | "AnyMeans" cut out of the beat; the camera goes back until both plug-ins stand side by side, the mark on the left, the name on the right | the same | 3D ArtFreq FX and ArtFreq |
| 640 - 746 | the end card: the 3D plug-ins have stopped exactly where its two windows are and become the real ones | the same | both real windows, playing |

- **Real**: each window is one recording of the plug-in (`i-tag`, `i-cut`, `j-*`: one script a take), whole or closer, never cut up and put together again. What is on the 3D plug-ins' screens is also a recording of the plug-in (`o-*`, `d-*`, `c-tag`, `e-logo`, `e-name`, `k-*`), playing the sound you hear.
- **Styling**: the plug-ins' metal, knobs and glass in 3D. The plug-ins have no 3D view.
- **Why ArtFreq FX opens the ads**: its canvas shows the beat and the drawing together (Carve + Draw). ArtFreq's shows only what ArtFreq plays, and "in this beat" over it was false advertising, in the owner's words.
- **The dials are a section of their own** between pictures 479 and 480: `edit.py --dials`, pictures 267 to 479 of the song's own count, because beats 44 to 60 of the song play once more (bar 60 sounds like bar 44). So nothing after them had to be made again; in the finished film everything from picture 480 on is 213 later. Takes `k-*`. What turns and what it does are one recording: `turn.py` reads the way of the pointer, the 3D dial is rendered at the same values. The camera stands still, so one plate is enough and only the dial is rendered again (`plate.py`, `STILL` in `cam.py`).
- **A take of ArtFreq without a licence must be shorter than about 18 s**, or its "Activate" box is in the picture. The takes start as late as they can (`start`).
- **The end card has the plug-ins' own names over the windows** (cut out of their headers), as the first version had: the owner missed them.
- **The name is cut over 4 bars, not 2**: eight letters in 2 bars are too narrow and get lost between the kicks.
- **How the 3D shots are made**: `plate.py` renders the unlit plug-in on a few pictures and, for every picture, where each point of the window is; `film3d.py` lays the recording on it, with the lens and motion blur that belong to it. Another recording on the same shot takes a minute, not hours.
- **Added in the edit** (`edit.py`, `../edit_h.py`): the pointer where the real one was, a ring when it clicks, the thumbnail of the file being carried, how close the view is, words, end card. ArtFreq FX is shown 3 pictures late: its playhead runs ahead of what is heard.
- **Added to the sound** (`mix.py`): a laptop key under each typed letter, 3 dB less bass for phones, a limiter, ArtFreq's level against the song. -14 LUFS.
- **True, and checked in the product**: ArtFreq Pro is the edition with ArtFreq FX and it contains ArtFreq, which is why the end card may say "included"; one-time purchase; VST3 on all three systems, AU on macOS. ArtFreq FX can add too; the first shot shows it.
- **Not to be claimed**: that ArtFreq FX takes a tag out of somebody else's beat (in a blind test with AI readers one of two read "cuts it out of the beat" that way), that nobody can hear it, that it survives MP3 or an upload, that it protects a beat.
- **Everything that matters is inside x 66-1014, y 285-1248**: Meta puts its own words and buttons over the rest of a paid Reel.
- **The face**: MakeHuman's head with its eyes open (CC0), `face_open.py`. **Emblems**: Simple Icons (the files are CC0; the marks belong to Apple, Microsoft and Linux's Tux to Larry Ewing).
- **Music**: "21", Arulo, Mixkit 445 (free licence: online ads are allowed; not TV, radio or games). Keys: Mixkit 2531. Neither is in this repository.
- **Thrown out by the owner**: 3D pictures of the sound (`scene_h.py`, `h-*.txt`), the version with Audacity (`audacity`, `edit_h.py`'s own shots), and the three cuts in `ad1`, the last of which opened on orange text.
- Build: `meta/v3/build.sh <ArtFreqAdReel> <song.wav> <2531.wav> <work dir>`, about 40 minutes on 4 cores.

## Ad I: `ad-artfreq-meta-tiger.mp4` (the third paid ad for Meta, to EDM, slower, more features)

1080 x 1920, 62.7 s at 124 BPM. The owner asked for "another one to some EDM music", "take your time showing the different features and knobs", "same style as those two, but a fresh one", chose the song and said yes to the tiger. Everything is in `meta/t`; it uses the tools of Ad H (`meta/v3`).

| Beats | Words | Picture |
| --- | --- | --- |
| 0 - 8 | "We hid a tiger in this drop" | 3D ArtFreq FX, the drop with the tiger in it (Carve + Draw), from the tiger to the whole plug-in |
| 8 - 20 | "ArtFreq adds images to your song" | the real window: the picture is carried in, dropped, pulled large, and its modes are clicked: Outline, Negative, Original |
| 20 - 32 | "You can also draw" | the real window: brush, Size, three strokes drawn next to the tiger |
| 32 - 40 | "Density" | 3D ArtFreq, still camera: the dial goes from 20 to 482 lines and the tiger appears |
| 40 - 48 | "Contrast" | the real window: 45 down to 12 and up to 62 dB |
| 48 - 58 | "It does text too" | the real window: Clear, Add text, WAIT FOR IT typed and pulled large |
| 58 - 64 | "Level" | 3D ArtFreq, still camera: -30 to -2.5 dB while the song builds up |
| 64 - 72 | "ArtFreq FX cuts it out of the song" (from beat 66) | the big drop, 3D ArtFreq FX: three strokes cut out of it |
| 72 - 84 | the same | the real window: the brush in Carve, stroke by stroke |
| 84 - 100 | "Carve", "Carve + Draw", "Stencil" | the real window: the modes are clicked with the tiger on the canvas |
| 100 - 108 | "Depth" | 3D ArtFreq FX, still camera: 0 to -80 dB, DEEPER goes out of the song |
| 108 - 114 | | 3D ArtFreq, AnyMeans' AM mark |
| 114 - 129.5 | end card | as in Ad H: both 3D plug-ins land where the card's real windows are |

- **One straight stretch of the song**, from its first drop (beat 32 of the song is beat 0 of the ad) to the end of its second. The takes run on the song's own clock (`start`, `until` in `t-*.txt`), so a script's beats are the ad's plus 32, and 4 more where the script says `song-bar.wav` (a two-bar pass that begins on an odd bar).
- **ArtFreq FX shows the two bars it heard last.** For the shots on the first beat of a drop it has therefore heard the drop's two bars just before (`song-drop.wav`, `song.wav`): what it shows is what you hear.
- **Stencil keeps only what is inside the picture**, so after the tiger there are two beats of silence before the song comes back. That is what the plug-in does, not an edit.
- **The tiger** (`tiger.png`, made by `tiger.py`): "Sumatran Tiger", photo of the Smithsonian's National Zoo, NZP-20110523-039MM, CC0. Cut out, more contrast, whiskers taken away and nose, mouth and eyes made stronger, because below 500 Hz fine lines run together. About a thousand more animal photos there are CC0. What the plug-ins show of it is not retouched: density 400 or 320, contrast 45, from 190 or 230 Hz up.
- **Added in the edit and to the sound**: as in Ad H. ArtFreq lies 4 to 8 dB lower than it comes out of the plug-in.
- **If strokes of the brush join up in a take**, the machine was busy and the display's pointer came late: `DemoTakes.h` now waits before the button goes down. Look at every stroke anyway, and read the number under every knob that is turned: "All checks passed" does not notice a pointer that missed the knob.
- **Music**: "Rising Forest", Diego Nava, Mixkit 471. Keys: Mixkit 2531. Neither is in this repository.
- Build: `meta/t/build.sh <ArtFreqAdReel> <471.mp3> <2531.wav> <work dir>`, about 40 minutes on 4 cores.

## How it is made

```
ArtFreq plug-in checkout (read only)
        |  tools/adreel            films the real editor on the real processor
        v
takes: <take>.mkv (every picture of the window, lossless), .wav (the plug-in's output), .json
        |  tools/cut_shots.py      crops the takes into the shots      -> assets/video, assets/img
        |  tools/mix_audio.py      cuts the takes' sound, adds the drums -> assets/audio/ad-mix.wav
        v
index.html + compositions/*.html   the HyperFrames film: shots, words, sound
        |  hyperframes render
        v
ad-artfreq-hookA.mp4
```

`tools/edit.py` holds the edit's numbers (which pictures of which take go where) for both scripts.

### 1. Filming the plug-in (`tools/adreel`)

`ArtFreqAdReel` compiles the plug-in's own sources from a checkout of the plug-in and opens its
real editor on its real processor, as the plug-in's `tools/DemoReel.cpp` does for the clips on
anymeansaudio.com. It plays the "DAW" itself (48 kHz, 30 pictures a second, 1600 samples of sound
per picture) and after each picture's sound takes a snapshot of the window. So a take's picture
`i` always belongs to its samples `[1600 i, 1600 (i + 1))`, and what the live view shows is what
was just heard.

- Drawings are made through the plug-in's own interface: text typed into the text box, the brush
  dragged over the canvas, a PNG dropped on the canvas and dragged out by its corner handles.
  The input is scripted (keys and mouse events sent to the window), so it is faster and
  steadier than a hand; it is not a screen recording of someone using it.
- Every take runs with Repeat on. A live shot in the ad starts where a later pass starts: the
  pass before is whole in the live view, and the sound of the same drawing starts on the cut.
  So the first picture of such a shot was drawn by the pass just before the one being heard
  (the same drawing, the same sound).
- ArtFreq FX's "dry" stretches are the rest at the start of each pass of the drawing: the loop
  passes through the plug-in untouched there, its output equal to its input sample for sample
  (delayed by the plug-in's latency). Mode is changed on the first picture of a pass, as a
  host's automation would change it.
- The loop ArtFreq FX works on is the plug-in repository's own test song (`makeSong` in
  `tools/DemoReel.cpp`, a synthetic 120 BPM loop), not a record.
- The plug-in's sources stay in its own checkout. `AdReel.cpp` includes `DemoReel.cpp` where
  it lies there, for the test song, the sunset picture and its helpers; the way a take is
  filmed follows that file, and a few helper lines are adapted from it and from
  `tools/Snapshot.cpp`.
- The still of ArtFreq's window in the offer shows the drawing a new instance opens with (the
  word "ArtFreq"), drawn with the view settings below.

Settings that differ from a fresh instance, all of them the plug-in's own controls:

| Setting | Here | Default | What it changes |
| --- | --- | --- | --- |
| Settings > FFT | 4096 | 8192 | how the live view and canvas draw: sharper in time for short passes |
| Settings > Levels, brightest | -30 dBFS (ArtFreq), -20 dBFS (ArtFreq FX) | 0 dBFS | the colours of the picture only: brighter, as in the demo clips on the site |
| Density | 512 lines | 256 | solid letters |
| Length, Repeat, Tempo | 1 bar (ArtFreq), 2 bars (ArtFreq FX), Repeat on, host at 120 or 160 BPM | 4 bars, off | how long a pass is |

Build and run (Linux; needs the plug-in's build dependencies, ffmpeg and a virtual display):

```sh
git clone --depth 1 --branch 8.0.15 https://github.com/juce-framework/JUCE.git <juce>
cmake -S tools/adreel -B <build> -G Ninja -DCMAKE_BUILD_TYPE=Release \
      -DADREEL_ARTFREQ_DIR=<ArtFreq-plug-in checkout> -DADREEL_JUCE_DIR=<juce>
cmake --build <build> --target ArtFreqAdReel
xvfb-run -a -s "-screen 0 2400x1600x24" <build>/ArtFreqAdReel_artefacts/Release/ArtFreqAdReel <takes>
```

The takes are large (about 300 MB) and are not kept in this repository; the shots cut from them are.

### 2. Shots and sound

```sh
python3 tools/cut_shots.py <takes>   # assets/video/*.mp4, assets/img/artfreq-window.png
python3 tools/mix_audio.py <takes>   # assets/audio/ad-mix.wav  (needs numpy)
```

- A shot is a crop of a take, scaled down with Lanczos to the size it is shown at. Nothing is
  retimed, recoloured or drawn on.
- The sound of the plug-in is only cut (on the same pictures as the shots), levelled and given
  a few milliseconds of fade at each cut. No EQ, reverb, pitch or time change.
- The drum loop under the proof is made in `mix_audio.py` from sines and noise (no samples).
- The mix is levelled to -14 LUFS with peaks under -1 dBTP.

### 3. The film

```sh
npm install
npx hyperframes lint
npx hyperframes check --no-cache
npm run render                       # ad-artfreq-hookA.mp4
```

The render carries HyperFrames' container tags; the file in this repository has them removed
without re-encoding: `ffmpeg -i in.mp4 -map 0 -map_metadata -1 -c copy -movflags +faststart out.mp4`.

`index.html` holds the shots and the sound; `compositions/` holds the words of each section.
Fonts (Inter, DM Mono) and the AnyMeans lockup are the website's own files, in `assets/`.

## Licences

ArtFreq is AGPL-3.0; `tools/adreel` builds on its sources. Inter and DM Mono are under the SIL
Open Font License (`assets/fonts/OFL-*.txt`), and so is Space Grotesk (`hero/assets/fonts`). The hand in Ad E
and the face in Ad F come from MakeHuman's base mesh (CC0).
