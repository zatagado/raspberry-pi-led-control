import board
import neopixel
import time
import math

class Blend:
    class Color:
        def __init__(self, color, t):
            self.color = color
            self.t = t

    def __init__(self, colors, num_pixels):
        self.colors = colors
        self.num_pixels = num_pixels

    def __iter__(self):
        self.index = 0
        self.color_a_index = 0
        self.color_b_index = 1
        return self

    def __next__(self):
        if self.index < self.num_pixels:
            t = self.index / self.num_pixels
            if (t > self.colors[self.color_b_index].t):
                self.color_a_index = self.color_b_index
                self.color_b_index = self.color_b_index + 1

            color = self.lerp_color(
                self.colors[self.color_a_index].color,
                self.colors[self.color_b_index].color,
                (t - self.colors[self.color_a_index].t) / (self.colors[self.color_b_index].t - self.colors[self.color_a_index].t)
            )
            self.index += 1
            return color
        else:
            raise StopIteration

    def lerp_color(self, a, b, t):
        r = int(self.lerp(0xFF0000 & a, 0xFF0000 & b, t)) & 0xFF0000
        g = int(self.lerp(0x00FF00 & a, 0x00FF00 & b, t)) & 0x00FF00
        b = int(self.lerp(0x0000FF & a, 0x0000FF & b, t)) & 0x0000FF
        return r | g | b
        

    def lerp(self, a, b, t):
        return a + (b - a) * t

def precalculate_blend_colors(blend):
    lookup_array = []
    for color in blend:
        lookup_array.append(color)
    return lookup_array

PIXEL_PIN = board.D12
NUM_PIXELS = 300
PIXEL_ORDER = neopixel.GRB

pixels = neopixel.NeoPixel(
    PIXEL_PIN, NUM_PIXELS, brightness=0.5, auto_write=False, pixel_order=PIXEL_ORDER
)

blend_num_pixels = 25
blend_colors = [
    Blend.Color(0xFF0000, 0),
    Blend.Color(0xFF0000, 0.2),
    Blend.Color(0xFFFFFF, 0.3),
    Blend.Color(0xFFFFFF, 0.7),
    Blend.Color(0xFF0000, 0.8),
    Blend.Color(0xFF0000, 1)
]

def blend_fast(start_index, lookup_array, blend_num_pixels):
    i = 0
    while i < NUM_PIXELS:
        color = lookup_array[i % blend_num_pixels]
        pixels[(i + start_index) % NUM_PIXELS] = color
        i += 1
    pixels.show()

def run_blend_fast(blend_colors, blend_num_pixels, interval):
    blend = Blend(blend_colors, blend_num_pixels)
    lookup_array = precalculate_blend_colors(blend)
    while True:
        start_index = 0
        while start_index < NUM_PIXELS:
            blend_fast(start_index, lookup_array, blend_num_pixels)
            start_index += 1
            time.sleep(interval)

def blend(start_index, blend):
    i = 0
    while i < NUM_PIXELS:
        for color in blend:
            pixels[(i + start_index) % NUM_PIXELS] = color
            i += 1
    pixels.show()

def run_blend(blend_colors, blend_num_pixels, interval):
    blend_iterator = Blend(blend_colors, blend_num_pixels)
    while True:
        start_index = 0
        while start_index < NUM_PIXELS:
            blend(start_index, blend_iterator)
            start_index += 1
            time.sleep(interval)

if __name__ == "__main__":
    # run_blend(blend_colors, blend_num_pixels, 0.001)
    run_blend_fast(blend_colors, blend_num_pixels, 0.1)