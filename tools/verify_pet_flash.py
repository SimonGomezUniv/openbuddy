"""Verify a flash-resident pack and atomically select it after the transfer."""

import binascii
import hashlib
import json
import os

pack_root = "/openbuddy/pets/" + PACK_ID
manifest_path = pack_root + "/manifest.json"
if os.stat(manifest_path)[6] > 8192:
    raise ValueError("Manifest too large")
with open(manifest_path) as handle:
    manifest = json.load(handle)
if (manifest.get("id") != PACK_ID or manifest.get("format") != "RGB565-BE"
        or manifest.get("version") != 1):
    raise ValueError("Unexpected transferred pack")
animations = manifest.get("animations")
if not isinstance(animations, dict) or not 1 <= len(animations) <= 16:
    raise ValueError("Invalid animation table")

buffer = bytearray(8192)
for animation in animations.values():
    name = animation.get("file", "")
    if (not isinstance(name, str) or "/" in name or "\\" in name
            or ".." in name or not name.endswith(".rgb565")):
        raise ValueError("Unsafe transferred filename")
    path = pack_root + "/" + name
    if os.stat(path)[6] != animation.get("bytes"):
        raise ValueError("Transferred size mismatch")
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            count = handle.readinto(buffer)
            if not count:
                break
            digest.update(memoryview(buffer)[:count])
    if binascii.hexlify(digest.digest()).decode() != animation.get("sha256"):
        raise ValueError("Transferred checksum mismatch: " + name)
    print("Verified:", name)

with open("/openbuddy/active.json.tmp", "w") as handle:
    json.dump({"pet": PACK_ID}, handle)
    handle.flush()
os.sync()
os.rename("/openbuddy/active.json.tmp", "/openbuddy/active.json")
try:
    os.remove(pack_root + "/openbuddy-install.json")
except OSError:
    pass
os.sync()
print("Pet activated from internal flash:", PACK_ID)
