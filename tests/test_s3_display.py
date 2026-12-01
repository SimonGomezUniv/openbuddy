import importlib.util
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

from s3lcd import board_config


class FakeFrameBuffer:
    def __init__(self):
        self.rectangles = []
        self.texts = []

    def fill_rect(self, x, y, w, h, color):
        self.rectangles.append((x, y, w, h, color))

    def text(self, text, x, y, color):
        self.texts.append((text, x, y, color))

    def fill(self, color):
        self.color = color


class S3DisplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        spec = importlib.util.spec_from_file_location("s3_display_test", root / "s3lcd/s3_display.py")
        cls.driver = importlib.util.module_from_spec(spec)
        cls.lv = types.SimpleNamespace(tick_inc=lambda _ms: None, timer_handler=lambda: None)
        modules = {"machine": types.SimpleNamespace(), "lcd_bus": types.SimpleNamespace(),
                   "lvgl": cls.lv, "axs15231b": types.SimpleNamespace(),
                   "framebuf": types.SimpleNamespace(), "board_config": board_config}
        with patch.dict(sys.modules, modules):
            spec.loader.exec_module(cls.driver)
        ui_spec = importlib.util.spec_from_file_location("buddy_ui_s3_test", root / "c6lcd/buddy_ui.py")
        cls.ui_module = importlib.util.module_from_spec(ui_spec)
        with patch.dict(sys.modules, {"board_config": board_config}):
            ui_spec.loader.exec_module(cls.ui_module)

    def setUp(self):
        self.lcd = object.__new__(self.driver.LCD)
        self.lcd.w, self.lcd.h = 480, 320
        self.lcd.orientation = "landscape"
        self.lcd.buffer = bytearray(self.lcd.w * self.lcd.h * 2)
        self.lcd.fb = FakeFrameBuffer()
        self.lcd.dirty = False

    def test_profile_matches_board_without_c6_peripherals(self):
        self.assertEqual((board_config.LCD_WIDTH, board_config.LCD_HEIGHT), (480, 320))
        self.assertEqual(board_config.BOOT_BUTTON, 0)
        self.assertFalse(board_config.HAS_SD)
        self.assertFalse(board_config.HAS_RGB_LED)
        self.assertEqual(board_config.LCD_QSPI_DATA, (21, 48, 40, 39))

    def test_pet_blit_converts_big_endian_to_framebuffer_byte_order(self):
        self.lcd.blit(b"\xf8\x00\x07\xe0\x00\x1f\xff\xff", 2, 3, 2, 2)
        start = (3 * self.lcd.w + 2) * 2
        self.assertEqual(self.lcd.buffer[start:start + 4], b"\x00\xf8\xe0\x07")
        start += self.lcd.w * 2
        self.assertEqual(self.lcd.buffer[start:start + 4], b"\x1f\x00\xff\xff")
        self.assertTrue(self.lcd.dirty)
        with self.assertRaises(ValueError):
            self.lcd.blit(b"\0\0", 479, 319, 2, 1)

    def test_brightness_clamped_and_orientation_fixed(self):
        levels = []
        self.lcd.panel = types.SimpleNamespace(set_backlight=levels.append)
        self.lcd.set_backlight(100)
        self.assertEqual(levels, [board_config.MAX_BACKLIGHT_PERCENT])
        self.lcd.set_orientation("landscape")
        with self.assertRaises(ValueError):
            self.lcd.set_orientation("portrait")

    def test_wide_ui_stays_inside_screen_without_touch_actions(self):
        class FakeLCD:
            w, h = 480, 320
            def __init__(self):
                self.rectangles, self.labels = [], []
            def fill_rect(self, x, y, width, height, _color):
                self.rectangles.append((x, y, width, height))
            def text(self, text, x, y, _fg, _bg, scale=1):
                self.labels.append((text, x, y, scale))

        class FakeBuddy:
            kind, state, label, info = "usb", "idle", "", ""
            passkey, confirm, hid_until, secure, pair_until = None, False, None, False, 0
            def pairing_open(self, _now):
                return False
            def online(self, _now):
                return False

        lcd = FakeLCD()
        ui = self.ui_module.BuddyUI(lcd, None)
        ui.draw(FakeBuddy(), 1000)
        for x, y, width, height in lcd.rectangles:
            self.assertGreaterEqual(x, 0)
            self.assertGreaterEqual(y, 0)
            self.assertLessEqual(x + width, lcd.w)
            self.assertLessEqual(y + height, lcd.h)
        for text, x, y, scale in lcd.labels:
            self.assertLessEqual(x + len(text) * 8 * scale, lcd.w)
            self.assertLessEqual(y + 8 * scale, lcd.h)


if __name__ == "__main__":
    unittest.main()
