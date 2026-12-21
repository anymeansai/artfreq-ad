"""The edit of the 15 s demo (demo/): ArtFreq FX on "Golden Storm" by Diego Nava (Mixkit, Mixkit
Stock Music Free License), 127 BPM. Read by cut_demo.py (pictures) and mix_audio.py (sound:
`python3 tools/mix_audio.py <takes> edit_demo`).

Two takes on one clock (tools/adreel: --takes g-live films g-win then g-live). Ad time t is take
picture ad0 + 30 t in both; ad 0 is the song's bar 6 (5 ms before it). The drop, bar 8, is ad
picture 113 (3.767 s); bars 10, 12 and 14 are pictures 226, 340 and 453. Each 2-bar pass of
ArtFreq FX from the drop carves one drawing into the song, in its first 0.68 s (750 Hz - 7.3 kHz):
  bar 8:  the planet (Carve + Draw), dropped on the canvas in g-win at ad 0.35 s
  bar 10: YOUR NAME (Carve + Draw)
  bar 12: the AnyMeans mark (Carve + Draw)
"""

PROJECT = "demo"
FPS = 30
SAMPLE_RATE = 48000
SAMPLES_PER_FRAME = SAMPLE_RATE // FPS
AD_FRAMES = 454
AD_SECONDS = AD_FRAMES / FPS      # 15.13 s: 8 bars, so it loops on the bar
BPM = 127.0


def f(frame):
    return frame / FPS


DROP, BAR10, BAR12 = f(113), f(226), f(340)
PRINT = 0.68                       # a drawing takes this long to print

# The live view from 100 Hz to 8.6 kHz (under its LIVE badge), 9:16 (the newest 0.75 s): the
# drawings (750 Hz - 7.3 kHz) fill y 71 - 1052, the words go under them.
W = dict(take="g-live", cam="plot", f_lo=100.3, f_hi=8600.0)

SHOTS = [
    # 0 - drop: the window's left part, big (1080 x 880). The planet is dropped on the canvas at
    # 0.35 s and dragged out; a push towards it all along (the window at 4 px a point: 2880 x 1760).
    dict(name="w1", take="g-win", cam="main", start=0.0, dur=DROP, out=(1080, 880),
         rects=[(0.0, (0, 0, 1600, 1304), "linear"), (1.6, (0, 40, 1520, 1279), "out"), (DROP, (40, 150, 1240, 1128), "inout")]),
    # the drop: the planet prints in, then drifts very slowly (3 % of the scroll's speed)
    dict(name="l1", **W, start=DROP, dur=f(170) - DROP, track=DROP + PRINT, settle=0.15, rate=0.03,
         zoom=[(DROP, 1.12, "linear"), (DROP + 0.25, 1.0, "out"), (f(170), 1.04, "inout")], origin=(1080, 561)),
    # the whole window, live
    dict(name="l1w", take="g-live", cam="main", start=f(170), dur=BAR10 - f(170), out=(1080, 660),
         rects=[(f(170), (0, 0, 2880, 1760), "linear"), (BAR10, (0, 0, 2880, 1760), "inout")]),
    # YOUR NAME carved in
    dict(name="l2", **W, start=BAR10, dur=f(283) - BAR10, track=BAR10 + PRINT, settle=0.15, rate=0.03,
         zoom=[(BAR10, 1.0, "linear"), (f(283), 1.05, "inout")], origin=(1080, 700)),
    dict(name="l2w", take="g-live", cam="main", start=f(283), dur=BAR12 - f(283), out=(1080, 660),
         rects=[(f(283), (0, 0, 2880, 1760), "linear"), (BAR12, (0, 0, 2880, 1760), "inout")]),
    # the AnyMeans mark prints in
    dict(name="l3", **W, start=BAR12, dur=12.5 - BAR12, track=BAR12 + PRINT, settle=0.15, rate=0.03,
         zoom=[(BAR12, 1.0, "linear"), (12.5, 1.04, "inout")], origin=(1080, 561)),
    # under the end card (571 Hz - 8.6 kHz, the lower 1170 px of the page): the mark, drifting
    dict(name="end", take="g-live", cam="plot", f_lo=571.0, f_hi=8600.0, start=12.5, dur=AD_SECONDS - 12.5, out=(1080, 1170),
         track=12.5, back=0.454, rate=0.03),
]

# The sound: ArtFreq FX's output in g-live (the song, carved), uncut; 3 dB lower, so its peaks
# (+0.9 dBFS in the take) sit under -2 dBFS and no limiter, here or in the renderer, touches it;
# its own loudness otherwise kept. It starts 0.9 picture (30 ms) earlier in the take, so the ad
# opens on bar 6's downbeat with its attack whole (the song's beats lead the frame grid).
SOUND = [
    dict(take="g-live", mark="ad0", offset=-0.9, at=0.0, seconds=AD_SECONDS, gain=-3.0, fade_in_ms=2.0, tail_ms=0.0, out_ms=12.0),
]
TARGET_LUFS = None
DRUMS = None
SECTIONS = (("build", 0, 3), ("drop", 4, 7), ("name", 8, 11), ("end", 12, 15))
STILLS = []
