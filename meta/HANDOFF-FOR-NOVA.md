# ArtFreq Meta ad: what Nova needs to know

Written by Claude, who has been making the ads, so that Nova can write the brief. As of 28 December 2026.

## Where it stands

- **There is no approved Meta ad.** Two rounds of two finished ads were rejected. Nothing has been run, so there is no performance data.
- The goal: a paid Meta ad for ArtFreq that people keep watching and that sells. Impressive, with 3D and close-ups, and it has to show the plug-ins being used for real.
- The owner wants 3 videos in total: two versions of one ad, and a third, different one.
- The last direction discussed is a skull in place of the face. **Not approved.** No skull image or model has been made or licensed.

## The products

| | ArtFreq | ArtFreq FX |
|---|---|---|
| What it is | An instrument | An effect that goes on a track |
| What it does | **Adds** sound to the song: text, drawings, images | **Takes sound out** of the song in the shape of text, drawings, images. It has modes that add, too |
| What its screen shows | Only what ArtFreq itself plays, never the rest of the beat | The song it is on, with the shapes in it |

- Both make pictures you can see in a spectrogram. ArtFreq FX comes in ArtFreq Pro, which also contains ArtFreq.
- VST3 on macOS, Windows and Linux, AU on macOS. No subscription. anymeansaudio.com

**Not possible, so never show or say it:** a picture that moves or animates, a 3D view inside the plug-in, taking an existing producer tag out of a beat. Also never promise that it can't be heard, survives an MP3 or an upload, or protects a beat.

## What the owner liked

- **Ad E** (`ad-artfreq-hookE.mp4`, 15 s): "Wow that turned out really good". Glossy 3D plug-in, extreme close-ups of a knob and a button, a hand on the screen. The note on it: too quick, show more of what the plug-in does.
- **Ad G, the demo** (`ad-artfreq-demo.mp4`, 39 s): "Sounds fine. Don't redo it". A pointer using the real window, no 3D.
- The end screen, built from the owner's own notes: emblem and ArtFreq / VST3 • AU / Apple, Windows and Linux emblems on their own line / anymeansaudio.com / small "No subscription" / both windows / "ArtFreq is included with ArtFreq FX".

The latest instruction is to combine the two: **the quality of the earlier ads with a few 3D assets, and the plug-ins actually working.**

## What Claude got wrong

1. **Fake plug-in parts.** Round 1 cut the real windows into pieces and rearranged them, so the typing was not in the real window. The owner had already said no false advertising.
2. **3D sound waves.** Round 1 spent much of its time on 3D landscapes of sound. The owner: nobody cares about a 3D render of a sound wave.
3. **Overcorrected.** Round 2 dropped 3D completely and became flat screen recordings. The owner called it terrible.
4. **Put another program in the ad.** Round 2 opened on Audacity, a real free audio editor, to show the beat and the picture together. To the owner it looked like a made-up DAW.
5. **Built without a clear yes.** Round 2 went ahead because the owner hadn't objected. Its ArtFreq FX caption was also changed before asking.
6. **Kept pitching false things.** After all that, Claude suggested a skull whose jaw opens and that rises out of the screen. The plug-in does neither.
7. **Kept using the face** until the owner was sick of it.
8. **Wrote like AI**: slogans, captions that explain the picture, invented people ("Sam's copy", "Kyle's copy").

## Rejected ideas

- The face, tic-tac-toe (makes it look like a game), a riser, the "copy" story
- Any 3D landscape of sound, any other program's window, a black hole where a picture was
- A camera flying around, "ArtFreq Pro comes with both"

## Rules that stand

1. Only whole, real windows, or the camera moving in on them. Everything on a plug-in's screen is real footage of it running.
2. If a shot says "in this beat", the beat has to be visible as well as heard. ArtFreq's own window can't show that. ArtFreq FX's can.
3. Make it obvious that ArtFreq adds and ArtFreq FX takes away, without suggesting that only one of them can do text, drawings or images.
4. No prices. Never the word "plug-in" on the end screen. No cover image.
5. Words have to sound like one producer talking to another. No taglines.
6. Mention near the end that you can see it in a spectrogram.
7. A different song from the last ones: "Rising Forest", "Talent in the Air" and "21" are used. Real, licensed music only.
8. A very simple sketch first, then a clear yes from the owner, then the build.
9. Only the artfreq-ad repository may be changed. The website is off limits for this work.

## What already exists and can be reused

- **3D models of both plug-in windows** with separate knobs, buttons and screens: `hero/saved/models/`. Any picture can go on their screens. Real footage of the plug-in playing on them has not been tried yet.
- **A tool that films the real plug-ins** being clicked, typed into and drawn in, along with their real sound: `tools/adreel`.
- Real footage of typing a tag, drawing a smiley, dropping in an image, and ArtFreq FX cutting letters. The scripts are `meta/i-*.txt`, about a minute each to film again.
- Ads E and F without words, so new captions take minutes: `hero/saved/`.
- Sketches: `meta/sketches/`. `face-3d-version.png` is the newest structure, but its face is rejected, and so is anything rising out of the screen.

## Limits to plan around

- Claude can't hear. Sound is measured, not listened to. Somebody has to listen before an ad goes live.
- The "test viewers" so far were AI, not people.
- New 3D takes about 25 seconds a frame, so 10 seconds of it is about 2 hours. Real footage takes minutes.
- The plug-ins can't be filmed inside a DAW without an ArtFreq Pro license key from the owner.
- Meta covers parts of a vertical ad. On a 1080 x 1920 frame, keep what matters between 66 and 1014 across and 285 and 1248 down.

## What the brief should decide

1. **The hook:** the exact first 3 seconds, picture and words. Everything else depends on it.
2. **The image** in place of the face. It has to be a still picture that reads on a phone in half a second.
3. **Who it's for and why they'd buy.** The ads so far show what ArtFreq does, not why a producer wants it. This is probably the biggest gap.
4. **How far 3D may go.** Is it only the plug-in's body, lighting and camera, or may anything leave the screen? The safest reading of the owner is the first.
5. **Shot by shot:** what is on screen, which plug-in, what the hand does, the exact caption, how many seconds.
6. **The music:** genre and mood.
7. **What the second version changes,** and what the third ad is.
8. **Where the ad sends people,** and whether that page explains ArtFreq FX.
