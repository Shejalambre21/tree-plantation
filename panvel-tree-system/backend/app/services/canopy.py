"""Vegetation analysis for aerial / drone / ground photos using plain RGB.

Excess-Green index (ExG = 2g - r - b on chromatic coordinates) gives the green fraction;
an HSV yellow/brown mask gives the stressed-leaf fraction. For best results feed a crop of
ONE tree canopy (drone GSD of ~1-3 cm/px). With a multispectral drone (NIR band) replace
ExG with NDVI = (NIR - Red) / (NIR + Red).
"""
from dataclasses import dataclass
import numpy as np
from PIL import Image


@dataclass
class Canopy:
    green_fraction: float
    yellow_brown_fraction: float


def analyze_canopy(path, max_side=512) -> Canopy:
    img = Image.open(path).convert("RGB")
    img.thumbnail((max_side, max_side))
    arr = np.asarray(img, dtype=np.float32)
    s = arr.sum(axis=2) + 1e-6
    r, g, b = arr[..., 0] / s, arr[..., 1] / s, arr[..., 2] / s
    green = (2 * g - r - b) > 0.05

    hsv = np.asarray(img.convert("HSV"), dtype=np.float32)
    hue, sat, val = hsv[..., 0] * 360 / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    yb = (hue >= 15) & (hue <= 65) & (sat > 0.25) & (val > 0.20) & (~green)
    return Canopy(float(green.mean()), float(yb.mean()))
