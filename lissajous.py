# Lissajous figure demo for SSD1309 on Raspberry Pi Pico (W 2)
# Draws random Lissajous curves indefinitely.

import math
import time
from machine import Pin, SPI
from ssd1309 import SSD1309_SPI

# Lightweight random helpers compatible with MicroPython
try:
    import urandom as _rng
except ImportError:  # fallback for CPython
    import random as _rng


def _rand_int(a, b):
    # inclusive [a, b]
    if hasattr(_rng, "getrandbits"):
        span = b - a + 1
        return a + (_rng.getrandbits(16) % span)
    else:
        return _rng.randint(a, b)


def _rand_float():
    if hasattr(_rng, "getrandbits"):
        return _rng.getrandbits(16) / 65535.0
    else:
        return _rng.random()


def _pick_params():
    # Choose frequencies in 1..7, prefer them not equal for interest
    a = _rand_int(1, 7)
    b = _rand_int(1, 7)
    if b == a:
        b = 1 + (a % 7)
    # Random phase in [0, 2π)
    delta = 2 * math.pi * _rand_float()
    return a, b, delta


def _draw_lissajous(oled, a, b, delta, samples=1800, show_every=1, delay_ms=0):
    w, h = oled.width, oled.height
    cx, cy = w // 2, h // 2
    # Keep a small margin from edges
    A = (w - 4) // 2
    B = (h - 4) // 2
    twopi = 2 * math.pi

    # Draw point-by-point and update the display incrementally
    shown_since = 0
    for i in range(samples + 1):
        t = (i / samples) * twopi
        x = int(cx + A * math.sin(a * t + delta))
        y = int(cy + B * math.sin(b * t))
        # Clamp to bounds just in case
        if x < 0:
            x = 0
        elif x >= w:
            x = w - 1
        if y < 0:
            y = 0
        elif y >= h:
            y = h - 1
        # Plot a single pixel to animate pixel-by-pixel
        oled.pixel(x, y, 1)
        shown_since += 1
        if shown_since >= show_every:
            oled.show()
            shown_since = 0
            if delay_ms:
                time.sleep_ms(delay_ms)


def run():
    # SPI0 on GP18 (SCK) / GP19 (MOSI); 8–10 MHz is safe
    spi = SPI(0, baudrate=10_000_000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(19))
    oled = SSD1309_SPI(
        128,
        64,
        spi,
        dc=Pin(20, Pin.OUT),
        res=Pin(21, Pin.OUT),
        cs=Pin(17, Pin.OUT),
        col_offset=0,
    )

    while True:
        oled.fill(0)
        oled.show()  # clear screen on device before animating
        a, b, delta = _pick_params()
        # Animate pixel-by-pixel; adjust show_every and delay_ms if needed for speed/smoothness
        _draw_lissajous(oled, a, b, delta, samples=2000, show_every=1, delay_ms=0)
        # Small pause to enjoy the completed figure before starting a new one
        time.sleep_ms(800)


# Allow running when this file is the entry point (useful for local testing)
if __name__ == "__main__":
    run()
