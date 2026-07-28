#!/usr/bin/env python3
"""До/после по небу + контактный лист чистых ч/б."""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = "results/2026-07-28_spb-dvory-kolodcy"
NW = os.path.join(BASE, "no-wires")
SRC = "sources/2026-07-28_spb-dvory-kolodcy"

try:
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
except Exception:
    fb = fs = ImageFont.load_default()

# ---- before/after: центральный кроп неба героя ----
orig = Image.open(os.path.join(SRC, "dvor-04.jpg")).convert("RGB")
clean = Image.open(os.path.join(NW, "dvor-04_clean-source.jpg")).convert("RGB")
W, H = orig.size
box = (int(W * 0.30), int(H * 0.28), int(W * 0.72), int(H * 0.70))  # область неба
oc = orig.crop(box); cc = clean.crop(box)
cw = 900; ch = int(cw * oc.height / oc.width)
oc = oc.resize((cw, ch), Image.LANCZOS); cc = cc.resize((cw, ch), Image.LANCZOS)
pad, top = 16, 44
ba = Image.new("RGB", (cw * 2 + pad * 3, ch + top + pad), (20, 20, 20))
d = ImageDraw.Draw(ba)
ba.paste(oc, (pad, top)); ba.paste(cc, (cw + pad * 2, top))
d.text((pad + 6, 8), "ДО (провода)", fill=(240, 240, 240), font=fb)
d.text((cw + pad * 2 + 6, 8), "ПОСЛЕ (чисто)", fill=(240, 240, 240), font=fb)
ba.save(os.path.join(BASE, "_wires_before_after.jpg"), quality=92)
print("before/after saved")

# ---- контактный лист чистых ч/б ----
rows = [("dvor-04", "kolodec-zvezda"), ("dvor-01", "kolodec-glubina"),
        ("dvor-03", "kolodec-simmetriya")]
cols = ["classic", "balanced", "rot180", "dramatic"]
TW, TH, PAD, LBL = 640, 480, 14, 30
GW = len(cols) * (TW + PAD) + PAD
GH = len(rows) * (TH + PAD + LBL) + PAD + LBL
sheet = Image.new("RGB", (GW, GH), (18, 18, 18))
dd = ImageDraw.Draw(sheet)
for ci, t in enumerate(cols):
    dd.text((PAD + ci * (TW + PAD) + 6, 6), t + " · без проводов", fill=(235, 235, 235), font=fs)
for ri, (src, nice) in enumerate(rows):
    y0 = PAD + LBL + ri * (TH + PAD + LBL)
    for ci, look in enumerate(cols):
        x = PAD + ci * (TW + PAD)
        im = Image.open(os.path.join(NW, f"{src}_{nice}_bw2-{look}.jpg")).convert("RGB")
        im.thumbnail((TW, TH), Image.LANCZOS)
        sheet.paste(im, (x + (TW - im.width) // 2, y0 + (TH - im.height) // 2))
        dd.text((x + 4, y0 + TH + 4), f"{src} · {nice}", fill=(150, 150, 150), font=fs)
sheet.save(os.path.join(BASE, "_contact_sheet_bw_nowires.jpg"), quality=90)
print("contact sheet saved")
