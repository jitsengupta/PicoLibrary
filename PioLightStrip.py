"""
# PioLightStrip.py
# Hardware PIO-based WS2812 (NeoPixel) driver for Raspberry Pi Pico and Pico 2 W (RP2350).
# Author: buonma98
"""

import time
import array
from Log import *

# Color constants
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 200, 0)

try:
    import rp2
    from machine import Pin

    @rp2.asm_pio(
        sideset_init=rp2.PIO.OUT_LOW,
        out_shiftdir=rp2.PIO.SHIFT_LEFT,
        autopull=True,
        pull_thresh=24,
    )
    def _ws2812_pio():
        T1 = 2
        T2 = 5
        T3 = 3
        wrap_target()
        label("bitloop")
        out(x, 1).side(0)[T3 - 1]
        jmp(not_x, "do_zero").side(1)[T1 - 1]
        jmp("bitloop").side(1)[T2 - 1]
        label("do_zero")
        nop().side(0)[T2 - 1]
        wrap()

    _PIO_AVAILABLE = True
except (ImportError, AttributeError):
    _PIO_AVAILABLE = False


class PioLightStrip:
    """
    PIO-based WS2812 / NeoPixel LED driver compatible with RP2040 and RP2350 (Pico 2 W).

    Parameters:
    ----------
    pin : int, optional
        GPIO pin connected to DIN of the LED ring/strip (default: 16)
    numleds : int, optional
        Number of addressable LEDs (default: 8)
    brightness : float, optional
        Global brightness multiplier from 0.0 to 1.0 (default: 0.2)
    sm_id : int, optional
        PIO StateMachine ID 0-7 (default: 0)
    rgb_order : str, optional
        Color channel ordering, "GRB" or "RGB" (default: "GRB")
    name : str, optional
        Identifier name for logging (default: "PioLightStrip")

    Examples:
    ---------
    1. ring = PioLightStrip(pin=16, numleds=8, brightness=0.2)
    2. ring.setColor((0, 0, 255))
    """

    FILLS = 0
    CHASES = 1
    RAINBOW = 2

    def __init__(
        self,
        pin=16,
        numleds=8,
        brightness=0.2,
        sm_id=0,
        rgb_order="GRB",
        name="PioLightStrip",
    ):
        self._pin_num = pin
        self._numleds = numleds
        self._brightness = max(0.0, min(1.0, brightness))
        self._rgb_order = rgb_order.upper()
        self._name = name
        self._pixels = [BLACK] * self._numleds
        self._sm_buffer = array.array("I", [0] * self._numleds)

        if _PIO_AVAILABLE:
            self._sm = rp2.StateMachine(
                sm_id, _ws2812_pio, freq=8_000_000, sideset_base=Pin(pin)
            )
            self._sm.active(1)
            Log.i(
                f"PioLightStrip: Initialized on GP{pin} with {numleds} LEDs "
                f"(PIO SM {sm_id}, brightness {self._brightness})"
            )
        else:
            self._sm = None
            Log.w("PioLightStrip: rp2/machine unavailable; running in mock mode.")

        self.off()

    def setBrightness(self, brightness):
        """Set the global brightness multiplier (0.0 to 1.0)."""
        self._brightness = max(0.0, min(1.0, brightness))

    def getBrightness(self):
        """Return the current brightness multiplier."""
        return self._brightness

    def setPixel(self, index, color, show=True):
        """Set a single pixel color (R, G, B)."""
        if 0 <= index < self._numleds:
            self._pixels[index] = color
            if show:
                self.show()

    def setColor(self, color, numPixels=None):
        """
        Set LEDs to a specific color up to numPixels; remaining LEDs turn OFF.
        """
        if numPixels is None or numPixels > self._numleds:
            count = self._numleds
        else:
            count = max(0, int(numPixels))

        for i in range(count):
            self._pixels[i] = color
        for i in range(count, self._numleds):
            self._pixels[i] = BLACK

        self.show()
        Log.i(f"{self._name}: setColor {color} ({count}/{self._numleds} LEDs)")

    def show(self):
        """Transmit current pixel buffer through the PIO state machine."""
        b = self._brightness
        order = self._rgb_order

        for i in range(self._numleds):
            r, g, b_val = self._pixels[i]
            adj_r = int(r * b)
            adj_g = int(g * b)
            adj_b = int(b_val * b)

            if order == "RGB":
                word = (adj_r << 16) | (adj_g << 8) | adj_b
            else:
                word = (adj_g << 16) | (adj_r << 8) | adj_b

            self._sm_buffer[i] = word

        if self._sm:
            self._sm.put(self._sm_buffer, 8)
            if hasattr(time, "sleep_us"):
                time.sleep_us(100)
            elif hasattr(time, "sleep_ms"):
                time.sleep_ms(1)
            else:
                time.sleep(0.001)

    def off(self):
        """Turn off all LEDs immediately."""
        self._pixels = [BLACK] * self._numleds
        self.show()

    def on(self):
        """Turn all LEDs on white."""
        self._pixels = [WHITE] * self._numleds
        self.show()

    def clear(self):
        """Alias for off()."""
        self.off()


if __name__ == "__main__":
    strip = PioLightStrip(pin=16, numleds=8, brightness=0.2)
    strip.setColor(BLUE)
    strip.setColor(GREEN)
    strip.off()
    Log.i("Testing complete - PioLightStrip verified")
