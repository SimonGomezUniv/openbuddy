"""Validate and select an existing internal-flash pet without copying it again."""

import json
import os
from pet_player import PetPlayer, read_json, safe_name

if not safe_name(PACK_ID):
    raise ValueError("Unsafe pack id")
root = "/openbuddy/pets/" + PACK_ID
try:
    os.stat(root + "/openbuddy-install.json")
except OSError as error:
    if error.args[0] != 2:
        raise
else:
    raise ValueError("Pet installation is incomplete")
manifest = read_json(root + "/manifest.json", 8192)
player = PetPlayer.__new__(PetPlayer)
player.pet_id = PACK_ID
player.root = root
player._validate(manifest)
with open("/openbuddy/active.json.tmp", "w") as handle:
    json.dump({"pet": PACK_ID}, handle)
    handle.flush()
os.sync()
os.rename("/openbuddy/active.json.tmp", "/openbuddy/active.json")
os.sync()
print("Pet activated from internal flash:", PACK_ID)
