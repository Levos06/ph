#!/usr/bin/env python3
"""Доработанный чёрно-белый + исправление композиционного баланса.

Проблема исходников: тёмная (тяжёлая) масса вверху-справа, светлая солнечная —
внизу-слева => кадр «перевёрнут», центр тяжести уезжает вверх.

Лечим тремя способами (рендерим все, выбор — глазами):
  balanced  — диагональный dodge&burn убирает ложную световую диагональ
  rot180    — поворот 180°, тяжесть уходит вниз (становится опорой)
  dramatic  — красный фильтр: небо в центре чернеет, тяжесть в центр (симметрия)
плюс classic — эталонная доводка ч/б без вмешательства в баланс.
"""
import os
import numpy as np
import cv2

SRC = "sources/2026-07-28_spb-dvory-kolodcy"
OUT = "results/2026-07-28_spb-dvory-kolodcy"
np.random.seed(42)  # воспроизводимое зерно


def load(p):
    bgr = cv2.imread(p, cv2.IMREAD_COLOR)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0


def save(g, p, q=93):
    if g.ndim == 2:
        g = np.repeat(g[:, :, None], 3, axis=2)
    im = np.clip(g * 255, 0, 255).astype(np.uint8)
    cv2.imwrite(p, cv2.cvtColor(im, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, q])


# ---- строительные блоки ----
def mixer(rgb, wr, wg, wb):
    """B&W через смешение каналов (управляет тем, как темнеет небо/светлеют стены)."""
    return np.clip(wr * rgb[:, :, 0] + wg * rgb[:, :, 1] + wb * rgb[:, :, 2], 0, 1)


def clahe(g, clip=2.0, grid=8):
    g8 = np.clip(g * 255, 0, 255).astype(np.uint8)
    c = cv2.createCLAHE(clipLimit=clip, tileGridSize=(grid, grid))
    return c.apply(g8).astype(np.float32) / 255.0


def clarity(g, amount=0.4, sigma=30):
    blur = cv2.GaussianBlur(g, (0, 0), sigma)
    return np.clip(g + amount * (g - blur), 0, 1)


def levels(g, lo=0.5, hi=99.5, out_lo=0.0, out_hi=1.0):
    a, b = np.percentile(g, [lo, hi])
    g = np.clip((g - a) / (b - a + 1e-6), 0, 1)
    return out_lo + g * (out_hi - out_lo)


def scurve(g, amount=0.45):
    smooth = g * g * (3 - 2 * g)          # smoothstep = мягкая S
    return np.clip((1 - amount) * g + amount * smooth, 0, 1)


def vignette(g, amount=0.24, soft=1.0):
    h, w = g.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    r = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    m = 1 - amount * np.clip((r - 0.4) / soft, 0, 1) ** 2
    return np.clip(g * m, 0, 1)


def diag_rebalance(g, strength=0.14):
    """Гасим световую диагональ: низ-лево темнее, верх-право светлее -> баланс."""
    h, w = g.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    t = (xx / w + (1 - yy / h)) / 2.0     # 1 в верх-право, 0 в низ-лево
    m = 1 + strength * (t - 0.5) * 2.0
    return np.clip(g * m, 0, 1)


def grain(g, amount=0.022):
    n = np.random.normal(0, amount, g.shape[:2]).astype(np.float32)
    w = 4 * g * (1 - g)                   # больше зерна в средних тонах
    return np.clip(g + n * w, 0, 1)


def sharpen(g, amount=0.3, sigma=1.1):
    blur = cv2.GaussianBlur(g, (0, 0), sigma)
    return np.clip(g + amount * (g - blur), 0, 1)


def sq(g):
    h, w = g.shape[:2]
    s = min(h, w)
    return g[(h - s) // 2:(h - s) // 2 + s, (w - s) // 2:(w - s) // 2 + s]


# ---- луки ----
def bw_classic(rgb):
    g = mixer(rgb, 0.50, 0.35, 0.15)      # сбалансированный «жёлтый фильтр»
    g = clahe(g, 2.0, 8)
    g = clarity(g, 0.34, 30)
    g = levels(g, 0.5, 99.5)
    g = scurve(g, 0.42)
    g = vignette(g, 0.22)
    g = grain(g, 0.020)
    g = sharpen(g, 0.30, 1.1)
    return g


def bw_dramatic(rgb):
    g = mixer(rgb, 0.80, 0.26, -0.06)     # «красный фильтр» -> тёмное небо
    g = clahe(g, 2.6, 8)
    g = clarity(g, 0.50, 30)
    g = levels(g, 0.3, 99.7)
    g = scurve(g, 0.58)
    g = np.clip(g ** 1.04, 0, 1)          # чуть плотнее тени
    g = vignette(g, 0.30)
    g = grain(g, 0.028)
    g = sharpen(g, 0.34, 1.1)
    return g


def bw_balanced(rgb):
    g = mixer(rgb, 0.50, 0.35, 0.15)
    g = clahe(g, 2.0, 8)
    g = clarity(g, 0.34, 30)
    g = levels(g, 0.5, 99.5)
    g = scurve(g, 0.42)
    g = diag_rebalance(g, 0.15)           # <-- убираем «переворот»
    g = vignette(g, 0.22)
    g = grain(g, 0.020)
    g = sharpen(g, 0.30, 1.1)
    return g


def bw_rot180(rgb):
    g = bw_classic(rgb)
    return cv2.rotate(g, cv2.ROTATE_180)


LOOKS = {
    "classic": bw_classic,
    "balanced": bw_balanced,
    "rot180": bw_rot180,
    "dramatic": bw_dramatic,
}

SELECTED = {
    "dvor-04": "kolodec-zvezda",
    "dvor-01": "kolodec-glubina",
    "dvor-03": "kolodec-simmetriya",
}


def main():
    for src, nice in SELECTED.items():
        rgb = load(os.path.join(SRC, src + ".jpg"))
        for name, fn in LOOKS.items():
            g = fn(rgb)
            base = f"{src}_{nice}_bw2-{name}"
            save(g, os.path.join(OUT, base + ".jpg"))
            print("ok:", base)
        # квадратный кроп для лучшего лука на этом кадре
        save(sq(bw_balanced(rgb)),
             os.path.join(OUT, f"{src}_{nice}_bw2-balanced_square.jpg"))


if __name__ == "__main__":
    main()
