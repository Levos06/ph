#!/usr/bin/env python3
"""Обработка петербургских дворов-колодцев: вытягивание теней, локальный
контраст, цветокоррекция и три художественных лука (natural / cinematic / bw).
"""
import os
import sys
import numpy as np
import cv2

SRC_DIR = "sources/2026-07-28_spb-dvory-kolodcy"
OUT_DIR = "results/2026-07-28_spb-dvory-kolodcy"
os.makedirs(OUT_DIR, exist_ok=True)


# ---------- I/O ----------
def load(path):
    bgr = cv2.imread(path, cv2.IMREAD_COLOR)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    return rgb


def save(rgb, path, quality=92):
    rgb8 = np.clip(rgb * 255.0, 0, 255).astype(np.uint8)
    bgr = cv2.cvtColor(rgb8, cv2.COLOR_RGB2BGR)
    cv2.imwrite(path, bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])


# ---------- helpers ----------
def to_lab(rgb):
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)  # L:0..100, a/b:-127..127


def to_rgb(lab):
    return np.clip(cv2.cvtColor(lab, cv2.COLOR_LAB2RGB), 0, 1)


def gray_world_wb(rgb, strength=0.35):
    """Мягкая нейтрализация паразитного оттенка (gray-world, частичная)."""
    means = rgb.reshape(-1, 3).mean(axis=0)
    gray = means.mean()
    gain = gray / (means + 1e-6)
    gain = 1.0 + (gain - 1.0) * strength
    return np.clip(rgb * gain, 0, 1)


def clahe_local_contrast(rgb, clip=2.0, grid=8):
    """Локальный контраст / раскрытие теней и лёгкий dehaze через CLAHE по L."""
    lab = to_lab(rgb)
    L = lab[:, :, 0]
    L8 = np.clip(L / 100.0 * 255.0, 0, 255).astype(np.uint8)
    cl = cv2.createCLAHE(clipLimit=clip, tileGridSize=(grid, grid))
    L8 = cl.apply(L8)
    lab[:, :, 0] = L8.astype(np.float32) / 255.0 * 100.0
    return to_rgb(lab)


def lift_shadows(rgb, shadow=0.35, highlight=-0.10):
    """Поднять тени, чуть придавить света (защита неба от выбивания)."""
    lab = to_lab(rgb)
    L = lab[:, :, 0] / 100.0
    # маска теней (гладкая) и светов
    sh_mask = (1.0 - L) ** 2
    hi_mask = L ** 2
    Ln = L + shadow * sh_mask * L ** 0.5 + highlight * hi_mask
    lab[:, :, 0] = np.clip(Ln, 0, 1) * 100.0
    return to_rgb(lab)


def clarity(rgb, amount=0.35, sigma=25):
    """Midtone local contrast — проявляет фактуру штукатурки/лепнины."""
    lab = to_lab(rgb)
    L = lab[:, :, 0]
    blur = cv2.GaussianBlur(L, (0, 0), sigma)
    Ln = L + amount * (L - blur)
    lab[:, :, 0] = np.clip(Ln, 0, 100)
    return to_rgb(lab)


def vibrance(rgb, amount=0.25):
    """Vibrance: сильнее тянем малонасыщенные цвета, бережём уже насыщенные."""
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    S = hsv[:, :, 1]
    hsv[:, :, 1] = np.clip(S + amount * (1.0 - S) * S ** 0.5, 0, 1)
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)


def split_tone(rgb, shadow_ab=(-2, -10), highlight_ab=(3, 12), pivot=0.5):
    """Тёпло-холодный грейд: тени -> синее, света -> тёплое (по L-маске)."""
    lab = to_lab(rgb)
    L = lab[:, :, 0] / 100.0
    w_hi = np.clip((L - pivot) / (1 - pivot), 0, 1) ** 1.2
    w_sh = np.clip((pivot - L) / pivot, 0, 1) ** 1.2
    lab[:, :, 1] += highlight_ab[0] * w_hi + shadow_ab[0] * w_sh
    lab[:, :, 2] += highlight_ab[1] * w_hi + shadow_ab[1] * w_sh
    return to_rgb(lab)


def vignette(rgb, amount=0.22, softness=1.0):
    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    cy, cx = h / 2, w / 2
    r = np.sqrt(((xx - cx) / (w / 2)) ** 2 + ((yy - cy) / (h / 2)) ** 2)
    mask = 1.0 - amount * np.clip((r - 0.4) / (softness), 0, 1) ** 2
    return np.clip(rgb * mask[:, :, None], 0, 1)


def unsharp(rgb, amount=0.6, sigma=1.2):
    blur = cv2.GaussianBlur(rgb, (0, 0), sigma)
    return np.clip(rgb + amount * (rgb - blur), 0, 1)


def square_crop(rgb):
    """Центральный квадрат — небо у этих кадров по центру, симметрия усиливается."""
    h, w = rgb.shape[:2]
    s = min(h, w)
    y0 = (h - s) // 2
    x0 = (w - s) // 2
    return rgb[y0:y0 + s, x0:x0 + s]


# ---------- looks ----------
def look_natural(rgb):
    x = gray_world_wb(rgb, 0.30)
    x = lift_shadows(x, shadow=0.38, highlight=-0.08)
    x = clahe_local_contrast(x, clip=1.8, grid=8)
    x = clarity(x, amount=0.28, sigma=28)
    x = vibrance(x, 0.20)
    x = unsharp(x, 0.5, 1.2)
    return x


def look_cinematic(rgb):
    x = gray_world_wb(rgb, 0.25)
    x = lift_shadows(x, shadow=0.30, highlight=-0.14)
    x = clahe_local_contrast(x, clip=2.4, grid=8)
    x = clarity(x, amount=0.42, sigma=30)
    x = split_tone(x, shadow_ab=(-3, -14), highlight_ab=(4, 15))
    x = vibrance(x, 0.26)
    x = vignette(x, amount=0.26, softness=1.0)
    x = unsharp(x, 0.6, 1.2)
    return x


def look_bw(rgb):
    x = gray_world_wb(rgb, 0.30)
    x = lift_shadows(x, shadow=0.30, highlight=-0.10)
    x = clahe_local_contrast(x, clip=2.6, grid=8)
    x = clarity(x, amount=0.50, sigma=30)
    lab = to_lab(x)
    L = lab[:, :, 0] / 100.0
    # S-кривая для графичного контраста
    L = np.clip(0.5 + 1.18 * (L - 0.5), 0, 1)
    gray = np.repeat(L[:, :, None], 3, axis=2)
    gray = vignette(gray, amount=0.24, softness=1.0)
    gray = unsharp(gray, 0.6, 1.2)
    return gray


LOOKS = {"natural": look_natural, "cinematic": look_cinematic, "bw": look_bw}

# лучшие кадры по композиции
SELECTED = {
    "dvor-04": "kolodec-zvezda",     # небо-звезда по центру, водоворот
    "dvor-01": "kolodec-glubina",    # виден низ двора, глубина
    "dvor-03": "kolodec-simmetriya", # чистая симметрия
}


def main():
    for src_name, nice in SELECTED.items():
        rgb = load(os.path.join(SRC_DIR, src_name + ".jpg"))
        for look_name, fn in LOOKS.items():
            out = fn(rgb)
            base = f"{src_name}_{nice}_{look_name}"
            save(out, os.path.join(OUT_DIR, base + ".jpg"))
            save(square_crop(out), os.path.join(OUT_DIR, base + "_square.jpg"))
            print("ok:", base)


if __name__ == "__main__":
    main()
