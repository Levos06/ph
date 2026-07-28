#!/usr/bin/env python3
"""Удаление проводов/тросов на небе через маску (black-hat) + инпейнтинг."""
import os
import numpy as np
import cv2

SRC = "sources/2026-07-28_spb-dvory-kolodcy"


def sky_mask(rgb):
    """Крупная яркая синеватая область в центре = небо."""
    R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    V = rgb.max(2)
    bluish = (B > 0.38) & (B >= R * 0.97) & (V > 0.42)
    m = (bluish * 255).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    # только самый крупный компонент = настоящее небо (не окна-отражения)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
    keep = np.zeros_like(m)
    if n > 1:
        biggest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        keep[lab == biggest] = 255
    return keep


def wire_mask(rgb, skym, bh_thresh=12, ksize=11):
    """Тонкие тёмные линии внутри неба."""
    gray = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    g8 = np.clip(gray * 255, 0, 255).astype(np.uint8)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (ksize, ksize))
    bh = cv2.morphologyEx(g8, cv2.MORPH_BLACKHAT, k)
    _, wm = cv2.threshold(bh, bh_thresh, 255, cv2.THRESH_BINARY)
    # только ВНУТРЕННЯЯ часть неба -> не трогаем границу неба с домами
    sky_in = cv2.erode(skym, np.ones((13, 13), np.uint8))
    wm = cv2.bitwise_and(wm, sky_in)
    wm = cv2.dilate(wm, np.ones((3, 3), np.uint8), iterations=1)
    return wm


def clean(rgb, **kw):
    skym = sky_mask(rgb)
    wm = wire_mask(rgb, skym, **kw)
    bgr = cv2.cvtColor(np.clip(rgb * 255, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
    out = cv2.inpaint(bgr, wm, 3, cv2.INPAINT_TELEA)
    rgb_out = cv2.cvtColor(out, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    return rgb_out, wm, skym


if __name__ == "__main__":
    # тест-визуализация на одном кадре
    p = os.path.join(SRC, "dvor-04.jpg")
    bgr = cv2.imread(p)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    out, wm, skym = clean(rgb)
    dbg = "results/2026-07-28_spb-dvory-kolodcy/_wire_debug"
    os.makedirs(dbg, exist_ok=True)
    # overlay: провода красным
    ov = np.clip(rgb * 255, 0, 255).astype(np.uint8).copy()
    ov[wm > 0] = [255, 0, 0]
    cv2.imwrite(dbg + "/mask.jpg", wm)
    cv2.imwrite(dbg + "/sky.jpg", skym)
    cv2.imwrite(dbg + "/overlay.jpg", cv2.cvtColor(ov, cv2.COLOR_RGB2BGR),
                [cv2.IMWRITE_JPEG_QUALITY, 88])
    cv2.imwrite(dbg + "/cleaned.jpg",
                cv2.cvtColor(np.clip(out * 255, 0, 255).astype(np.uint8), cv2.COLOR_RGB2BGR),
                [cv2.IMWRITE_JPEG_QUALITY, 92])
    print("wire px:", int((wm > 0).sum()), "sky px:", int((skym > 0).sum()))
