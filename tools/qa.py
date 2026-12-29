"""Verify live strings, size budgets and archive coverage. No emulator writes."""

import sys, zlib, re, struct
from gbt import *
from assets import unpack

RAM = 0x08000000
TEXT = 0x08804000


def addr(x):
    return TEXT + x - (128 if x < 0xD45C0 else 0xB0)


def load_state(name):
    p = WORK / "emulator/states" / (name + ".z")
    a = zlib.decompress(p.read_bytes())
    if a[20:29] != b"ULJS00025" or a[77:83] != b"Memory" or word(a, 105) != 33554432:
        raise ValueError("Unrecognized PPSSPP state")
    return a[109 : 109 + 33554432], a[113 + 33554432 : 113 + 33554432 + 2097152]


def validate(visual=False, state=None):
    b = (SRC / "BOOT.BIN").read_bytes()
    rs = records(b)
    tr = read(TARGET)
    original = (SRC / "gundam.dat").read_bytes()
    image = OUTPUT.read_bytes()
    e = image[EBOOT : EBOOT + LENGTH]
    placements = read(SRC / "placements.json")
    verify(e, rs, tr, placements)
    if state:
        ram, vram = load_state(state)
        for k, r in rs.items():
            pointer = addr(placements[k])
            assert cstr(ram, pointer - RAM) == tr[k]["en"].encode(r["encoding"]), k
            assert all(word(ram, addr(j) - RAM) == pointer for j in r["refs"]), k
        print(
            "PPSSPP RAM matches all records and references.",
            state,
            len(vram),
            "VRAM bytes",
        )
    extra = []
    for ch in set("".join(t["en"] for t in tr.values())):
        if ch == "\n":
            continue
        start = 0xE48B0 + (ord(ch) - 32) * 2
        glyph = b[start : start + 2] if ch.isascii() else ch.encode("cp932")
        assert glyph in b[0xE49E8:0xE8010], ch
    # Reference estimates for proportional text. Keep all string substitutions intact.
    limits = {
        "prologue": (12, 316),
        "mission": (14, 232),
        "creation": (14, 230),
        "menu": (14, 300),
        "mission_menu": (14, 268),
        "pause": (14, 268),
        "versus": (14, 280),
        "results": (14, 280),
    }
    report = {}
    for k, r in rs.items():
        group = r["group"]
        v = tr[k]["en"]
        report[k] = dict(
            group=group,
            contexts=r["contexts"],
            target=hex(addr(placements[k])),
            references=len(r["refs"]),
        )
        if group not in limits:
            continue
        if "%s" in v:
            pilot = "W" * 10  # Maximum confirmed in the in-game ABC tab.
            values = {
                "0D1370": (pilot,),
                "0CF064": (
                    max(
                        [
                            tr[u]["en"]
                            for u, q in rs.items()
                            if q["group"] == "unit" and q["offset"] <= 0xC2600
                        ],
                        key=width,
                    ),
                ),
                "0CF0A0": (pilot, "Master Sergeant", "Commander"),
                "0CF0C4": (pilot,),
            }
            v = v % values[k]
        elif "%d" in v:
            v = v % tuple(4 for _ in r["tokens"])
        size, limit = limits[group]
        if group == "mission" and any(s.endswith(".objective") for s in r["contexts"]):
            limit = 224
        report[k].update(px=width(v, size), limit=limit)
        if width(v, size) > limit:
            extra.append((k, width(v, size), limit, v))
    print("Layout flags", extra)
    # Check unchanged and localized assets independently through both indices.
    i = (SRC / "gundam.idx").read_bytes()
    changed = set()
    copies = 0
    fes = {}
    assets = {}
    for k, p, x, n in catalog(i):
        a = image[GUNDAM + x : GUNDAM + x + n]
        if a != original[x : x + n]:
            changed.add(k)
            assets[p] = a
        if p.endswith(".fes"):
            start = struct.unpack_from("<H", a, 18)[0]
            assert a[start:].isascii(), p
            fes[Path(p).stem] = k
    assert set(fes) == {
        name.split(".")[0] for row in rs.values() for name in row["contexts"]
    }
    assert changed == set(map(int, read(SRC / "graphics.json"))) | {3140}
    f = image[FILESET : FILESET + 31227904]
    for name, p, loc, x, l, n in sets(f):
        if p in assets:
            assert unpack(f[x : x + n]) == assets[p], p
            copies += 1
    # Scan for the old serialized fields in the live ELF, excluding expected tables.
    residual = []
    for k, r in rs.items():
        data = r["jp"].encode(r["encoding"]) + b"\0"
        if len(data) < 5:
            continue
        for m in re.finditer(re.escape(data), e[0xC1D70:0xEC480]):
            p = m.start() + 0xC1D70
            if not (0xD0A08 <= p < 0xD0D40 or 0xE48B0 <= p < 0xE8CB0):
                residual.append((k, hex(p)))
    print("Residual source matches", residual[:20])
    print(
        len(changed),
        "archive changes,",
        copies,
        "FSTS copies,",
        len(fes),
        "FES pools checked",
    )
    if visual:
        dump(SRC / "layout.json", report)
    if extra or residual:
        raise SystemExit(1)


if __name__ == "__main__":
    validate(
        "--write" in sys.argv,
        sys.argv[sys.argv.index("--state") + 1] if "--state" in sys.argv else None,
    )
