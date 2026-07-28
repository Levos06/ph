#!/usr/bin/env python3
"""Убрать провода на исходнике и пере-рендерить все луки (цвет + ч/б)."""
import os
import numpy as np
import cv2

import process as P
import bw_refine as BW
from wire_removal import clean

SRC = "sources/2026-07-28_spb-dvory-kolodcy"
OUT = "results/2026-07-28_spb-dvory-kolodcy/no-wires"
os.makedirs(OUT, exist_ok=True)

SEL = {
    "dvor-04": "kolodec-zvezda",
    "dvor-01": "kolodec-glubina",
    "dvor-03": "kolodec-simmetriya",
}

BW_LOOKS = [
    ("bw2-classic", BW.bw_classic),
    ("bw2-balanced", BW.bw_balanced),
    ("bw2-rot180", BW.bw_rot180),
    ("bw2-dramatic", BW.bw_dramatic),
]

for src, nice in SEL.items():
    bgr = cv2.imread(os.path.join(SRC, src + ".jpg"))
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    rgb, wm, _ = clean(rgb)
    print(f"{src}: убрано проводов ~{int((wm>0).sum())} px")
    # сохраним и чистый исходник (пригодится для будущих правок)
    cv2.imwrite(os.path.join(OUT, f"{src}_clean-source.jpg"),
                cv2.cvtColor(np.clip(rgb*255,0,255).astype(np.uint8), cv2.COLOR_RGB2BGR),
                [cv2.IMWRITE_JPEG_QUALITY, 95])
    # цвет
    P.save(P.look_natural(rgb),   os.path.join(OUT, f"{src}_{nice}_natural.jpg"))
    P.save(P.look_cinematic(rgb), os.path.join(OUT, f"{src}_{nice}_cinematic.jpg"))
    # ч/б
    for name, fn in BW_LOOKS:
        BW.save(fn(rgb), os.path.join(OUT, f"{src}_{nice}_{name}.jpg"))
    print("  готово:", src)

print("ALL DONE")
