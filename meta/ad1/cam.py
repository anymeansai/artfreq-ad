"""Where the camera is. It stands still, but for one move: back from the close-up to the whole window while the typed word plays."""
PULL = (43, 97)                                                  # pictures of the only move
CLOSE = ((1.5, -5.4, 5.7), (1.62, -.12, 0), 32, .30)
WHOLE = ((0, -5.4, 26.4), (0, -1.0, 0), 46, 0)                     # the whole window, straight on; the words go above it
CANVAS = ((-1.40, -4.0, 20.0), (-1.40, -.10, 0), 48, 0)            # the canvas fills the picture


def CAM(f):
    if f >= 222: return CANVAS
    k = min(1, max(0, (f - PULL[0]) / (PULL[1] - PULL[0]))); k = k * k * k * (k * (6 * k - 15) + 10); mix = lambda a, b: a + (b - a) * k
    return tuple(map(mix, CLOSE[0], WHOLE[0])), tuple(map(mix, CLOSE[1], WHOLE[1])), mix(CLOSE[2], WHOLE[2]), mix(CLOSE[3], WHOLE[3])
