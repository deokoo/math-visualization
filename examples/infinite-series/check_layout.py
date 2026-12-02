# -*- coding: utf-8 -*-
"""Stitch 21 preview frames into a contact sheet for layout inspection."""
from PIL import Image, ImageDraw
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "preview_grid")
files = sorted(f for f in os.listdir(D) if f.startswith("k") and f.endswith(".png"))
ims = [Image.open(os.path.join(D, f)).convert("RGB") for f in files]
w, h = ims[0].size
cols = 5
rows = (len(ims) + cols - 1) // cols
canvas = Image.new("RGB", (cols * w, rows * (h + 18)), (18, 18, 20))
dr = ImageDraw.Draw(canvas)
for i, im in enumerate(ims):
    r, c = divmod(i, cols)
    x, y = c * w, r * (h + 18)
    canvas.paste(im, (x, y))
    dr.text((x + 5, y + h + 2), files[i], fill=(240, 240, 240))
out = os.path.join(HERE, "preview_contact.jpg")
canvas.save(out, quality=90)
print(out, canvas.size)
