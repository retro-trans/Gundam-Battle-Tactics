"""Validate/edit a local bilingual export, then write only English + fingerprints."""

from gbt import TARGET, SRC, records, read, dump, build
import sys
import re

b = (SRC / "BOOT.BIN").read_bytes()
rs = records(b)
local = TARGET.with_name("strings.json")
draft = read(local if local.exists() else TARGET)
if set(draft) != set(rs):
    raise ValueError("Missing or unrecognized record IDs")
result = {}
for key, v in draft.items():
    assert re.fullmatch("[0-9A-F]{6}", key)
    if "jp" in v and v["jp"] != rs[key]["jp"]:
        raise ValueError("Stale export at " + key)
    result[key] = {"sha": v["sha"], "en": v["en"]}
build(b, rs, result)
print("English only", len(result), result["0C3580"])
if "--write" in sys.argv:
    dump(TARGET, result)
