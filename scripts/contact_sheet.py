#!/usr/bin/env python3
"""Собрать обзорный контактный лист: 3 кадра x (оригинал + 3 лука)."""
import os
from PIL import Image, ImageDraw, ImageFont

SRC = "sources/2026-07-28_spb-dvory-kolodcy"
OUT = "results/2026-07-28_spb-dvory-kolodcy"

rows = [
    ("dvor-04", "kolodec-zvezda"),
    ("dvor-01", "kolodec-glubina"),
    ("dvor-03", "kolodec-simmetriya"),
]
cols = [
    ("оригинал", None),
    ("natural", "natural"),
    ("cinematic", "cinematic"),
    ("bw", "bw"),
]

TW, TH = 640, 480          # размер миниатюры
PAD, LBL = 14, 30
GW = len(cols) * (TW + PAD) + PAD
GH = len(rows) * (TH + PAD + LBL) + PAD + LBL

sheet = Image.new("RGB", (GW, GH), (245, 245, 245))
draw = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    fsm = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
except Exception:
    font = fsm = ImageFont.load_default()

# заголовки колонок
for ci, (title, _) in enumerate(cols):
    x = PAD + ci * (TW + PAD)
    draw.text((x + 6, 6), title, fill=(20, 20, 20), font=font)

for ri, (src, nice) in enumerate(rows):
    y0 = PAD + LBL + ri * (TH + PAD + LBL)
    for ci, (title, look) in enumerate(cols):
        x = PAD + ci * (TW + PAD)
        if look is None:
            path = os.path.join(SRC, src + ".jpg")
        else:
            path = os.path.join(OUT, f"{src}_{nice}_{look}.jpg")
        im = Image.open(path).convert("RGB")
        im.thumbnail((TW, TH), Image.LANCZOS)
        ox = x + (TW - im.width) // 2
        oy = y0 + (TH - im.height) // 2
        sheet.paste(im, (ox, oy))
        draw.text((x + 4, y0 + TH + 4), f"{src} · {nice}", fill=(60, 60, 60), font=fsm)

sheet.save(os.path.join(OUT, "_contact_sheet.jpg"), quality=90)
print("saved contact sheet", sheet.size)
