"""Single-threaded firmware loop: BLE callbacks never perform LCD drawing."""

import os
import json
import sys
import time

from machine import Pin
import board_config as cfg
from buddy_ble import BuddyBLE
from buddy_usb import BuddyUSB
from buddy_ui import BuddyUI
from pet_player import PetPlayer, read_json, safe_name

if cfg.DISPLAY_DRIVER == "axs15231b":
    from s3_display import LCD, rgb
else:
    from st7789 import LCD, rgb

if cfg.HAS_SHARED_SPI:
    from shared_spi import SharedSPI
if cfg.HAS_SD:
    from storage import Storage
if cfg.HAS_RGB_LED:
    from neopixel import NeoPixel


ORIENTATION_FILE = "openbuddy-orientation.txt"
FLIP = cfg.ORIENTATION_FLIP
PET_RETRY_MS = 3000
PET_SLOW_RETRY_MS = 30000
PET_FAST_ATTEMPTS = 20


def load_orientation():
    if not FLIP:
        return cfg.DEFAULT_ORIENTATION
    try:
        with open(ORIENTATION_FILE) as handle:
            name = handle.read().strip()
    except OSError:
        return cfg.DEFAULT_ORIENTATION
    return name if name in FLIP else cfg.DEFAULT_ORIENTATION


def save_orientation(name):
    try:
        with open(ORIENTATION_FILE, "w") as handle:
            handle.write(name)
    except OSError:
        pass


def run():
    bus = SharedSPI() if cfg.HAS_SHARED_SPI else None
    lcd = LCD(load_orientation(), bus=bus)
    led = NeoPixel(Pin(cfg.RGB_LED), 1) if cfg.HAS_RGB_LED else None
    if led is not None:
        led[0] = (0, 0, 0)
        led.write()
    buddy = None
    storage = Storage(bus) if cfg.HAS_SD else None
    player = None
    ui = None
    try:
        if storage is None:
            player = PetPlayer(lcd)
        elif storage.mount():
            player = PetPlayer(lcd)

        def asset_status():
            result = {"sd": storage is not None and storage.mounted,
                      "pet": player.pet_id if player is not None and player.available else None}
            if hasattr(lcd, "touch_ready"):
                result["touch"] = lcd.touch_ready
            return result

        def reload_pet():
            nonlocal player
            if storage is None:
                if player is not None:
                    player.close()
                player = PetPlayer(lcd)
                if ui is not None:
                    ui.player = player
                return
            try:
                storage.close()
                if player is not None:
                    player.close()
                if storage.mount(attempts=1):
                    player = PetPlayer(lcd)
                    ui.player = player
            except OSError as error:
                print("Pet reload failed:", error)

        def next_flash_pet():
            nonlocal player
            if cfg.HAS_SD:
                return False
            pet_ids = []
            try:
                names = os.listdir(cfg.PET_DIRECTORY)
            except OSError:
                return False
            for pet_id in sorted(names):
                if not safe_name(pet_id):
                    continue
                try:
                    manifest = read_json(cfg.PET_DIRECTORY + "/" + pet_id + "/manifest.json", 8192)
                except (OSError, ValueError, TypeError):
                    continue
                if (manifest.get("id") == pet_id and manifest.get("version") == 1
                        and manifest.get("format") == "RGB565-BE"):
                    pet_ids.append(pet_id)
            if not pet_ids:
                print("No installed flash pets found")
                return False
            current = player.pet_id if player is not None and player.available else None
            next_index = (pet_ids.index(current) + 1) % len(pet_ids) if current in pet_ids else 0
            pet_id = pet_ids[next_index]
            try:
                with open(cfg.PET_SELECTION + ".tmp", "w") as handle:
                    json.dump({"pet": pet_id}, handle)
                    handle.flush()
                os.sync()
                os.rename(cfg.PET_SELECTION + ".tmp", cfg.PET_SELECTION)
                os.sync()
                if player is not None:
                    player.close()
                player = PetPlayer(lcd)
                ui.player = player
                ui.invalidate()
                print("Pet selected:", pet_id)
                return player.available
            except OSError as error:
                print("Pet selection failed:", error)
                return False

        def focus_vscode():
            now = time.ticks_ms()
            if usb.online(now):
                return usb.ui_action("focus_vscode", now)
            if buddy.secure and buddy.online(now):
                return buddy.ui_action("focus_vscode")
            return False

        def next_flash_pet():
            nonlocal player
            if cfg.HAS_SD:
                return False
            pet_ids = []
            try:
                names = os.listdir(cfg.PET_DIRECTORY)
            except OSError:
                return False
            for pet_id in sorted(names):
                if not safe_name(pet_id):
                    continue
                try:
                    manifest = read_json(cfg.PET_DIRECTORY + "/" + pet_id + "/manifest.json", 8192)
                except (OSError, ValueError, TypeError):
                    continue
                if (manifest.get("id") == pet_id and manifest.get("version") == 1
                        and manifest.get("format") == "RGB565-BE"):
                    pet_ids.append(pet_id)
            if not pet_ids:
                print("No installed flash pets found")
                return False
            current = player.pet_id if player is not None and player.available else None
            next_index = (pet_ids.index(current) + 1) % len(pet_ids) if current in pet_ids else 0
            pet_id = pet_ids[next_index]
            try:
                with open(cfg.PET_SELECTION + ".tmp", "w") as handle:
                    import json
                    json.dump({"pet": pet_id}, handle)
                    handle.flush()
                os.sync()
                os.rename(cfg.PET_SELECTION + ".tmp", cfg.PET_SELECTION)
                os.sync()
                if player is not None:
                    player.close()
                player = PetPlayer(lcd)
                ui.player = player
                ui.invalidate()
                print("Pet selected:", pet_id)
                return player.available
            except OSError as error:
                print("Pet selection failed:", error)
                return False

        def focus_vscode():
            now = time.ticks_ms()
            if usb.online(now):
                return usb.ui_action("focus_vscode", now)
            if buddy.secure and buddy.online(now):
                return buddy.ui_action("focus_vscode")
            return False

        buddy = BuddyBLE(asset_status=asset_status)
        usb = BuddyUSB(asset_status=asset_status)
        ui = BuddyUI(lcd, led, player)
        if hasattr(lcd, "set_touch_controls"):
            lcd.set_touch_controls(next_flash_pet, focus_vscode)
        pet_attempts = 0
        pet_retry_at = time.ticks_add(time.ticks_ms(), PET_RETRY_MS)
        button = (Pin(cfg.BOOT_BUTTON, Pin.IN, Pin.PULL_UP)
                  if cfg.BOOT_BUTTON is not None else None)
        raw_level = button.value() if button is not None else 1
        stable_level = raw_level
        changed_at = time.ticks_ms()
        pressed_at = None
        long_sent = False
        print("OpenBuddy ready; hold BOOT 3s to allow BLE pairing")
        while True:
            now = time.ticks_ms()
            if button is not None:
                level = button.value()
                if level != raw_level:
                    raw_level = level
                    changed_at = now
                if level != stable_level and time.ticks_diff(now, changed_at) >= 30:
                    stable_level = level
                    if level == 0:
                        pressed_at = now
                        long_sent = False
                    else:
                        if pressed_at is not None and not long_sent:
                            if buddy.confirm is not None:
                                buddy.button()  # BLE pairing needs a physical confirmation.
                            elif FLIP:
                                name = FLIP[lcd.orientation]
                                lcd.set_orientation(name)
                                save_orientation(name)
                                ui.invalidate()
                        pressed_at = None
                if (pressed_at is not None and not long_sent
                        and time.ticks_diff(now, pressed_at) >= 3000):
                    buddy.button(long_press=True)
                    long_sent = True
            if (not (player is not None and player.available)
                    and time.ticks_diff(now, pet_retry_at) >= 0):
                pet_attempts += 1
                pet_retry_at = time.ticks_add(
                    now, PET_RETRY_MS if pet_attempts < PET_FAST_ATTEMPTS else PET_SLOW_RETRY_MS)
                reload_pet()
            buddy.tick(now)
            usb.tick(now)
            pairing = buddy.pairing_open(now) or buddy.passkey is not None
            displayed = usb if usb.online(now) and not pairing else buddy
            ui.draw(displayed, now)
            if hasattr(lcd, "present"):
                lcd.present()
            time.sleep_ms(20)
    except Exception as error:
        sys.print_exception(error)
        try:
            with open("openbuddy-error.txt", "w") as handle:
                if buddy is not None:
                    handle.write("\n".join(buddy.diagnostics) + "\n")
                sys.print_exception(error, handle)
                handle.flush()
            os.sync()
        except OSError:
            pass
        lcd.fill_rect(0, 0, lcd.w, lcd.h, 0)
        lcd.text("OPENBUDDY ERROR", 12, 20, rgb(255, 60, 60), 0, 2)
        lcd.text(str(error)[:36], 12, 65, rgb(220, 220, 220), 0)
        if hasattr(lcd, "present"):
            lcd.present()
        raise
    finally:
        if buddy is not None:
            buddy.close()
        if player is not None:
            player.close()
        if storage is not None:
            storage.close()
        if led is not None:
            led[0] = (0, 0, 0)
            led.write()
