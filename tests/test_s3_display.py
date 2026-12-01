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

    def rect(self, x, y, w, h, color, fill=False):
        self.rectangles.append((x, y, w, h, color, fill))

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
        class FakeLabel:
            def __init__(self, _parent):
                self.text = ""
            def set_text(self, text):
                self.text = text
            def center(self):
                pass
            def set_style_text_color(self, *_args):
                pass

        class FakeButton:
            instances = []
            def __init__(self, _parent):
                self.callbacks = []
                self.states = set()
                self.__class__.instances.append(self)
            def set_pos(self, x, y):
                self.pos = (x, y)
            def set_size(self, w, h):
                self.size = (w, h)
            def set_style_radius(self, *_args):
                pass
            def set_style_bg_color(self, *_args):
                pass
            def set_style_bg_opa(self, *_args):
                pass
            def set_style_border_color(self, *_args):
                pass
            def set_style_border_width(self, *_args):
                pass
            def add_event_cb(self, callback, event, _user_data):
                self.callbacks.append((callback, event))
            def add_state(self, state):
                self.states.add(state)
            def remove_state(self, state):
                self.states.discard(state)

        cls.FakeButton = FakeButton
        cls.lv = types.SimpleNamespace(
            tick_inc=lambda _ms: None, timer_handler=lambda: None,
            button=FakeButton, label=FakeLabel, screen_active=lambda: object(),
            DISPLAY_ROTATION=types.SimpleNamespace(_90=1),
            PART=types.SimpleNamespace(MAIN=0), OPA=types.SimpleNamespace(COVER=255),
            STATE=types.SimpleNamespace(DISABLED=128), EVENT=types.SimpleNamespace(CLICKED=7),
            color_hex=lambda value: value,
        )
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

    def test_touch_zones_select_pet_and_focus_without_state_gate(self):
        calls = []

        class FakeI2CBus:
            def __init__(self, **_kwargs):
                pass

        class FakeDevice:
            def __init__(self, *_args):
                self.responses = []
            def write(self, _data):
                pass
            def read(self, buf):
                buf[:] = self.responses.pop(0)

        i2c = types.SimpleNamespace(I2C=types.SimpleNamespace(
            Bus=FakeI2CBus, Device=lambda *_args: device))
        device = FakeDevice()
        modules = {"i2c": i2c}
        lcd = object.__new__(self.driver.LCD)
        lcd.w, lcd.h = 480, 320
        lcd.fb = FakeFrameBuffer()
        lcd.dirty = False
        lcd.touch_ready = False
        lcd.touch_device = None
        lcd.touch_command = None
        lcd.touch_response = None
        lcd.touch_was_pressed = False
        lcd.touch_action = None
        with patch.dict(sys.modules, modules):
            self.assertTrue(lcd.set_touch_controls(
                lambda: calls.append("pet"), lambda: calls.append("focus")))
        self.assertEqual(lcd.fb.texts, [])  # Actions are touch zones, not drawn buttons.

        def packet(x, y, event):
            return bytes((0, 1, (event << 6) | ((x >> 8) & 0x0F), x & 255,
                          (y >> 8) & 0x0F, y & 255, 0, 0))

        # Portrait-native point maps into the right half of the landscape screen.
        device.responses = [packet(230, 179, 2), packet(230, 179, 1)]
        lcd._poll_touch()
        self.assertEqual(calls, [])
        lcd._poll_touch()
        self.assertEqual(calls, ["pet"])

        # A tap on the left half requests focus even without a READY check.
        device.responses = [packet(230, 347, 2), packet(230, 347, 1)]
        lcd._poll_touch()
        lcd._poll_touch()
        self.assertEqual(calls, ["pet", "focus"])



if __name__ == "__main__":
    unittest.main()
