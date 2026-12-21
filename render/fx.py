"""Bild-Effekte: Nebel, Filmkorn, Vignette, Flackern (OpenCV, uint8)."""
import cv2
import numpy as np

from .draw import OH, OW


class Fx:
    def __init__(self, seed=1):
        rng = np.random.default_rng(seed)
        sw, sh = OW // 4, OH // 4
        # Vignette (Multiplikator 0..255)
        yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32)
        d = np.sqrt(((xx - OW / 2) / (OW * 0.62)) ** 2 + ((yy - OH * 0.48) / (OH * 0.62)) ** 2)
        v = np.clip(1.0 - 0.55 * np.clip(d - 0.25, 0, 1) ** 1.4, 0.25, 1.0)
        self.vig = cv2.merge([(v * 255).astype(np.uint8)] * 3)
        # Nebel-Textur (doppelt so breit, zum Scrollen)
        n = rng.random((sh // 4, sw // 2)).astype(np.float32)
        n = cv2.resize(n, (sw * 2, sh), interpolation=cv2.INTER_CUBIC)
        n = cv2.GaussianBlur(n, (0, 0), 14)
        n = (n - n.min()) / (n.max() - n.min() + 1e-6)
        n = np.clip((n - 0.35) * 1.8, 0, 1)
        tint = np.array([0x55, 0x3B, 0x2A], dtype=np.float32)    # BGR von #2A3B55
        self.fog = (n[:, :, None] * tint[None, None, :] * 0.17).astype(np.uint8)
        self.fog_w, self.fog_h = sw, sh
        # Filmkorn (8 Bilder, positiv, klein)
        self.grain = [rng.integers(0, 9, (sh, sw), dtype=np.uint8) for _ in range(8)]

    def apply(self, frame, i, fps=30, flicker=1.0, fog_speed=0.8, fog_amount=1.0, grain_amount=1.0):
        # Flackern (Helligkeit)
        if abs(flicker - 1.0) > 0.002:
            frame = cv2.convertScaleAbs(frame, alpha=flicker, beta=0)
        # Nebel
        off = int((i * fog_speed) % self.fog_w)
        crop = self.fog[:, off:off + self.fog_w]
        fog = cv2.resize(crop, (OW, OH), interpolation=cv2.INTER_LINEAR)
        if fog_amount != 1.0:
            fog = cv2.convertScaleAbs(fog, alpha=fog_amount)
        frame = cv2.add(frame, fog)
        # Korn
        g = cv2.resize(self.grain[(i // 2) % 8], (OW, OH), interpolation=cv2.INTER_NEAREST)
        if grain_amount != 1.0:
            g = cv2.convertScaleAbs(g, alpha=grain_amount)
        frame = cv2.add(frame, cv2.merge([g, g, g]))
        # Vignette
        return cv2.multiply(frame, self.vig, scale=1 / 255.0)


def flicker_value(i, fps, kind="ruhig", seed=0):
    t = i / fps
    base = 1.0 + 0.018 * np.sin(t * 7.0 + seed) + 0.012 * np.sin(t * 17.3 + seed * 2)
    if kind == "unruhig":
        base += 0.10 * (np.sin(t * 31.0 + seed) > 0.93)
        base -= 0.18 * (np.sin(t * 23.0 + seed * 3) > 0.96)
    return float(np.clip(base, 0.55, 1.15))
