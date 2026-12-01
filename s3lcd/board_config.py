"""Hardware profile for the JC4832W535 / JC3248W535EN ESP32-S3 board."""

DISPLAY_DRIVER = "axs15231b"
HAS_SD = False
HAS_SHARED_SPI = False
HAS_RGB_LED = False
ORIENTATION_FLIP = {}

# The board's BOOT key is GPIO0 and is active low. A short press does nothing;
# a long press opens BLE pairing, while a press confirms an authenticated pair.
BOOT_BUTTON = 0

DEFAULT_ORIENTATION = "landscape"
PET_STAGE = (42, 94, 104, 104)

# Codex Pets may be copied to the ESP32-S3 filesystem separately. The default
# firmware uses the built-in face when this path is absent.
PET_DIRECTORY = "/openbuddy/pets"
PET_SELECTION = "/openbuddy/active.json"

LCD_WIDTH = 480
LCD_HEIGHT = 320
MAX_BACKLIGHT_PERCENT = 80

# QSPI and touch pins mirror the documented JC3248W535EN board wiring.
LCD_QSPI_CS = 45
LCD_QSPI_SCK = 47
LCD_QSPI_DATA = (21, 48, 40, 39)
LCD_BACKLIGHT = 1
TOUCH_SDA = 4
TOUCH_SCL = 8
TOUCH_I2C_ADDRESS = 0x3B
