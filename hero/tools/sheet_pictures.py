"""The pictures as the sheets that fall onto the canvas: twice the size, with the name of the file in the corner.
    python3 sheet_pictures.py <assets/tex dir>"""
import os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scene')]
from PIL import Image, ImageDraw, ImageFont
d = sys.argv[1]; F = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'fonts', 'SpaceGrotesk-Medium.ttf')
for n, (x0, y1, size) in {'main': (.285, .975, 66), 'fx': (.330, .930, 58)}.items():        # the sheet's top left corner, as in carve.py SHEET
    p = Image.open(f'{d}/pic-{n}.png').convert('L'); p = p.resize((p.width * 2, p.height * 2), Image.LANCZOS); ImageDraw.Draw(p).text((x0 * p.width + 34, (1 - y1) * p.height + 26), 'face_depth.png', font=ImageFont.truetype(F, size), fill=205); p.save(f'{d}/sheet-{n}.png')
