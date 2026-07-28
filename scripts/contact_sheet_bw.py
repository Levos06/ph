#!/usr/bin/env python3
"""Контактный лист по доработанным ч/б: 3 кадра x 4 лука."""
import os
from PIL import Image, ImageDraw, ImageFont

OUT = "results/2026-07-28_spb-dvory-kolodcy"
rows = [("dvor-04", "kolodec-zvezda"), ("dvor-01", "kolodec-glubina"),
        ("dvor-03", "kolodec-simmetriya")]
cols = ["classic", "balanced", "rot180", "dramatic"]

TW, TH, PAD, LBL = 640, 480, 14, 30
GW = len(cols) * (TW + PAD) + PAD
GH = len(rows) * (TH + PAD + LBL) + PAD + LBL
sheet = Image.new("RGB", (GW, GH), (18, 18, 18))
draw = ImageDraw.Draw(sheet)
try:
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
except Exception:
    fb = fs = ImageFont.load_default()

for ci, title in enumerate(cols):
    draw.text((PAD + ci * (TW + PAD) + 6, 6), title, fill=(235, 235, 235), font=fb)

for ri, (src, nice) in enumerate(rows):
    y0 = PAD + LBL + ri * (TH + PAD + LBL)
    for ci, look in enumerate(cols):
        x = PAD + ci * (TW + PAD)
        im = Image.open(os.path.join(OUT, f"{src}_{nice}_bw2-{look}.jpg")).convert("RGB")
        im.thumbnail((TW, TH), Image.LANCZOS)
        sheet.paste(im, (x + (TW - im.width) // 2, y0 + (TH - im.height) // 2))
        draw.text((x + 4, y0 + TH + 4), f"{src} · {nice}", fill=(150, 150, 150), font=fs)

sheet.save(os.path.join(OUT, "_contact_sheet_bw.jpg"), quality=90)
print("saved", sheet.size)
