"""Deploy only known firmware files, leaving bonding keys and the SD untouched."""

import argparse
from pathlib import Path
import subprocess
import sys

FILES = ("board_config.py", "shared_spi.py", "sdcard_spi.py", "storage.py",
         "st7789.py", "buddy_protocol.py", "buddy_ble.py", "buddy_usb.py", "pet_player.py",
         "buddy_ui.py", "companion.py", "orientation_demo.py", "main.py")
S3_FILES = ("board_config.py", "s3_display.py", "buddy_protocol.py", "buddy_ble.py",
            "buddy_usb.py", "pet_player.py", "buddy_ui.py", "companion.py", "main.py")
S3_VENDOR_FILES = ("axs15231b.py", "_axs15231b_init.py", "axs15231.py")


def main():
    parser = argparse.ArgumentParser(description="Deploy OpenBuddy MicroPython files without erasing flash")
    parser.add_argument("--port", default="COM9")
    parser.add_argument("--board", choices=("c6", "s3"), default="c6",
                        help="hardware profile to deploy (default: c6)")
    args = parser.parse_args()
    project = Path(__file__).resolve().parents[1]
    root = project / ("s3lcd" if args.board == "s3" else "c6lcd")
    files = S3_FILES if args.board == "s3" else FILES
    shared_root = project / "c6lcd"
    command = [sys.executable, "-u", "-m", "mpremote", "connect", args.port]
    if args.board == "s3":
        command.extend(["resume", "exec", "import os; 'lib' in os.listdir('/') or os.mkdir('/lib')"])
        for name in S3_VENDOR_FILES:
            command.extend(["+", "fs", "cp", str(root / "vendor" / name), ":lib/" + name])
    for index, name in enumerate(files):
        if index or args.board == "s3":
            command.append("+")
        source_root = root if name in ("board_config.py", "s3_display.py") else shared_root
        command.extend(["fs", "cp", str(source_root / name), ":" + name])
    try:
        subprocess.run(command, check=True)
    except subprocess.CalledProcessError as error:
        parser.exit(1, "Deployment failed: %s\n" % error)
    finally:
        reset = [sys.executable, "-m", "mpremote", "connect", args.port]
        if args.board == "s3":
            reset.append("resume")
        reset.append("reset")
        subprocess.run(reset, timeout=20, check=False)


if __name__ == "__main__":
    main()
