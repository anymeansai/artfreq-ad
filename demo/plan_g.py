"""The demo of ArtFreq and ArtFreq FX, 20 bars of a song at 122 BPM (tools/adreel --takes demo, demo/g-*.txt)."""
import os
B = 60 / 122 * 30                                                   # pictures a beat
at = lambda beat: int(beat * B + 1e-6)
FRAMES = at(80); POINTER = 2.3
CANVAS, WHOLE, NEAR = (0, 824, 500), (0, 720, 560), (112, 490, 500)      # x and width in points of the window, its top edge in the frame
SHOTS = [
    (0, 'g-draw', *CANVAS),
    (at(12), 'g-type', 715, 405, 0),                                # close: Add Text, the letters
    (at(16), 'g-type', *CANVAS),
    (at(28), 'g-drop', *CANVAS),
    (at(40), 'g-drop', 22, 405, 0),                                 # close: Density
    (at(48), 'g-fx', *WHOLE),
    (at(50), 'g-fx', *NEAR),                                        # close: painted into the song
    (at(60), 'g-fx', *WHOLE),                                       # Live
    (at(64), 'g-live', 186, 490, 500),                              # the same, with its picture full
    (at(72), 'g-live', 0, 720, 880),
]
WORDS = [(0, at(12) - 1, ('ArtFreq plays', 'what you draw')), (at(28), at(40) - 1, ('You can drop in', 'a picture too')), (at(48), at(60) - 1, ('ArtFreq FX goes', 'on your mix'))]
CARD = (at(72), at(73), at(74))
FILES = {'g-drop': os.path.dirname(os.path.abspath(__file__)) + '/moth.png'}
