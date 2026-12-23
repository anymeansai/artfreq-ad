"""Linear picture -> finished picture: bloom, a filmic curve, lens and grain."""
import numpy as np, cv2, os
os.environ.setdefault('OPENCV_IO_ENABLE_OPENEXR', '1')


def read_exr(p):
    import OpenImageIO as oiio
    i = oiio.ImageInput.open(p); s = i.spec(); a = i.read_image(0, 0, 0, 3, 'float'); i.close(); return np.asarray(a, np.float32).reshape(s.height, s.width, 3)


def bloom(a, amount=.10, thresh=.9, radii=(4, 10, 26, 70, 180), weights=(.32, .26, .2, .13, .09)):
    k = a.shape[0] / 1920
    l = a.max(2, keepdims=True); b = np.minimum(a, 30) * np.clip((l - thresh) / (l + 1e-4), 0, 1)
    out = np.zeros_like(a)
    for r, w in zip(radii, weights):
        r = max(r * k, .6); d = max(1, int(r / 4))
        s = cv2.resize(b, (max(1, a.shape[1] // d), max(1, a.shape[0] // d)), interpolation=cv2.INTER_AREA) if d > 1 else b
        s = cv2.GaussianBlur(s, (0, 0), r / d)
        out += w * (cv2.resize(s, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_CUBIC) if d > 1 else s)
    return a + amount * out * 10 * .55


def curve(x):
    """ACES-like shoulder, applied mostly to luminance so the embers keep their hue."""
    def f(v): return np.clip((v * (2.51 * v + .03)) / (v * (2.43 * v + .59) + .14), 0, 1)
    x = np.maximum(x, 0) * .72
    m = x.max(2, keepdims=True) + 1e-6
    hue = x / m * f(m)                       # keeps the hue
    chan = f(x)                              # burns to white
    t = np.clip((m - .8) / 6, 0, 1) * .65 + .15
    return hue * (1 - t) + chan * t


def grade(a, frame=0, grain=.012, vignette=.22, ca=.0009, bloom_amount=.10, exposure=1.0):
    a = bloom(a * exposure, bloom_amount); h, w = a.shape[:2]
    if ca:
        for ch, s in ((0, 1 + ca), (2, 1 - ca)):
            M = np.float32([[s, 0, (1 - s) * w / 2], [0, s, (1 - s) * h / 2]])
            a[..., ch] = cv2.warpAffine(a[..., ch], M, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j].astype(np.float32); a *= (1 - vignette * np.clip((x * x * .55 + y * y * .75), 0, 1.6) ** 1.4)[..., None]
    a = curve(a); s = np.where(a <= .0031308, a * 12.92, 1.055 * np.power(np.maximum(a, 1e-8), 1 / 2.4) - .055)
    if grain:
        g = np.random.default_rng(1000 + frame).normal(0, 1, (h, w, 1)).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), .7)[..., None] * 1.6
        s = s + g * grain * (1 - .6 * s.mean(2, keepdims=True))
    return np.clip(s, 0, 1)


if __name__ == '__main__':
    import sys
    from PIL import Image
    for p in sys.argv[1:]:
        Image.fromarray((grade(read_exr(p)) * 255 + .5).astype(np.uint8)).save(p.replace('.exr', '.png'))
