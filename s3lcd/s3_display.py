"""JC3248W535 AXS15231B display adapter for the LVGL MicroPython build."""

import time
import framebuf
import machine
import lcd_bus
import lvgl as lv
import axs15231b as panel
import board_config as cfg


def rgb(r, g, b):
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3)


class LCD:
    def __init__(self, orientation=cfg.DEFAULT_ORIENTATION, bus=None):
        if orientation != "landscape" or bus is not None:
            raise ValueError("Unsupported S3 display configuration")
        self.orientation = orientation
        self.w, self.h = cfg.LCD_WIDTH, cfg.LCD_HEIGHT
        self.spi = machine.SPI.Bus(host=1, sck=cfg.LCD_QSPI_SCK,
                                   quad_pins=cfg.LCD_QSPI_DATA)
        self.bus = lcd_bus.SPIBusFast(spi_bus=self.spi, dc=cfg.TOUCH_SCL,
                                      cs=cfg.LCD_QSPI_CS, freq=40000000,
                                      spi_mode=3, quad=True)
        self.panel = panel.AXS15231B(
            self.bus, 320, 480, backlight_pin=cfg.LCD_BACKLIGHT,
            color_space=lv.COLOR_FORMAT.RGB565, rgb565_byte_swap=True,
            backlight_on_state=panel.STATE_PWM)
        self.panel.set_power(True)
        self.panel.set_backlight(cfg.MAX_BACKLIGHT_PERCENT)
        self.panel.init()
        self.panel.set_rotation(lv.DISPLAY_ROTATION._90)
        self.buffer = bytearray(self.w * self.h * 2)
        self.fb = framebuf.FrameBuffer(self.buffer, self.w, self.h, framebuf.RGB565)
        self.canvas = lv.canvas(lv.screen_active())
        self.canvas.remove_style_all()
        self.canvas.set_pos(0, 0)
        self.canvas.set_buffer(self.buffer, self.w, self.h, lv.COLOR_FORMAT.RGB565)
        self.dirty = True
        self.last_tick = time.ticks_ms()

    def set_backlight(self, percent):
        self.panel.set_backlight(max(0, min(percent, cfg.MAX_BACKLIGHT_PERCENT)))

    def set_orientation(self, name):
        if name != self.orientation:
            raise ValueError("S3 display orientation is fixed")

    def clear_all(self, color=0):
        self.fb.fill(color)
        self.dirty = True

    def fill_rect(self, x, y, w, h, color):
        self.fb.fill_rect(x, y, w, h, color)
        self.dirty = True

    def blit(self, buf, x, y, w, h):
        if (x < 0 or y < 0 or x + w > self.w or y + h > self.h
                or len(buf) != w * h * 2):
            raise ValueError("Bitmap is outside the S3 display")
        for row in range(h):
            src = row * w * 2
            dst = ((y + row) * self.w + x) * 2
            for col in range(w):
                self.buffer[dst + col * 2] = buf[src + col * 2 + 1]
                self.buffer[dst + col * 2 + 1] = buf[src + col * 2]
        self.dirty = True

    def text(self, text, x, y, fg, bg, scale=1):
        if not text:
            return
        width, height = len(text) * 8 * scale, 8 * scale
        if x < 0 or y < 0 or x + width > self.w or y + height > self.h:
            raise ValueError("Text is outside the S3 display")
        self.fb.fill_rect(x, y, width, height, bg)
        if scale == 1:
            self.fb.text(text, x, y, fg)
        else:
            small = bytearray(len(text) * 8)
            mono = framebuf.FrameBuffer(small, len(text) * 8, 8, framebuf.MONO_HLSB)
            mono.text(text, 0, 0, 1)
            for py in range(8):
                for px in range(len(text) * 8):
                    if mono.pixel(px, py):
                        self.fb.fill_rect(x + px * scale, y + py * scale,
                                          scale, scale, fg)
        self.dirty = True

    def present(self):
        now = time.ticks_ms()
        delta = time.ticks_diff(now, self.last_tick)
        if delta > 0:
            lv.tick_inc(delta)
        self.last_tick = now
        if self.dirty:
            self.canvas.invalidate()
            self.dirty = False
        lv.timer_handler()
