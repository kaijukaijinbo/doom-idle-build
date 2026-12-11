#!/usr/bin/env python3
"""
render_helpers.py — shared primitives for deliverable D (final, non-creature
procedural assets). Not used by the temp-art (G) generators, which
deliberately stay flat/placeholder — this module is for genuinely shaded,
palette-correct output.

hex_rgb: '#RRGGBB' -> (r,g,b). bayer_dither_fill: ordered 4x4 Bayer dither
between two colors at a given mix ratio — Art Bible section 4.2 requires
ordered dithering or stepped bands for any gradient, never soft
anti-aliasing, so this is the one approved way to fake a third tone from
two palette colors.
"""
import numpy as np
from PIL import Image

BAYER_4X4 = np.array([
    [0, 8, 2, 10],
    [12, 4, 14, 6],
    [3, 11, 1, 9],
    [15, 7, 13, 5],
], dtype=np.float32) / 16.0


def hex_rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def bayer_mask(w, h):
    tile = np.tile(BAYER_4X4, (h // 4 + 1, w // 4 + 1))
    return tile[:h, :w]


def bayer_dither_fill(size, color_a, color_b, mix):
    """RGBA uint8 array, ordered-dithered between color_a (hex) and
    color_b (hex) at ratio mix (0=all a, 1=all b)."""
    w, h = size
    thresh = bayer_mask(w, h)
    mask = thresh < mix
    a = np.array(hex_rgb(color_a) + (255,), dtype=np.uint8)
    b = np.array(hex_rgb(color_b) + (255,), dtype=np.uint8)
    arr = np.empty((h, w, 4), dtype=np.uint8)
    arr[~mask] = a
    arr[mask] = b
    return arr


def new_canvas(size, fill_hex):
    img = Image.new("RGBA", size, hex_rgb(fill_hex) + (255,))
    return img


def array_to_image(arr):
    return Image.fromarray(arr, mode="RGBA")


def paste_array(img, arr, pos=(0, 0)):
    patch = array_to_image(arr)
    img.paste(patch, pos)
