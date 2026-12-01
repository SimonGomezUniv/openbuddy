"""Prepare one OpenBuddy pack directory on internal flash without deleting user files."""

import json
import os


def valid_name(value):
    return (isinstance(value, str) and 1 <= len(value) <= 64
            and value[0] in "abcdefghijklmnopqrstuvwxyz0123456789"
            and all(character in "abcdefghijklmnopqrstuvwxyz0123456789-" for character in value))


def mkdir_if_missing(path):
    try:
        os.mkdir(path)
    except OSError as error:
        if error.args[0] != 17:
            raise


if not valid_name(PACK_ID):
    raise ValueError("Unsafe pack id")

mkdir_if_missing("/openbuddy")
mkdir_if_missing("/openbuddy/pets")
pack_root = "/openbuddy/pets/" + PACK_ID
try:
    os.stat(pack_root)
except OSError as error:
    if error.args[0] != 2:
        raise
    os.mkdir(pack_root)
else:
    complete = True
    try:
        with open(pack_root + "/manifest.json") as handle:
            existing = json.load(handle)
    except OSError as error:
        if error.args[0] != 2:
            raise
        try:
            with open(pack_root + "/openbuddy-install.json") as handle:
                existing = json.load(handle)
        except OSError:
            raise ValueError("Refusing to overwrite an unrecognized flash directory")
        complete = False
    if existing.get("id") != PACK_ID or existing.get("format") != "RGB565-BE":
        raise ValueError("Existing directory is not this OpenBuddy pack")
    if complete and not REPLACE:
        raise ValueError("Pack already exists; explicitly allow replacement")

with open(pack_root + "/openbuddy-install.json", "w") as handle:
    json.dump({"id": PACK_ID, "format": "RGB565-BE", "version": 1}, handle)
    handle.flush()
os.sync()
print("Internal flash target ready:", pack_root)
