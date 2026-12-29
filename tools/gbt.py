"""Extract and rebuild ULJS00025 1.02. Run from the project root using Python 3.11."""

from pathlib import Path
import hashlib, struct, re, collections, sys, json, subprocess, os
from assets import ROOT, SRC, catalog, sets
import pycdlib

VERSION = "0.1.3"
SHA = "db0831c2eedb3e9576aa5bc6ff5ea04210b95d6ad6f07a368a753611dde68071"
WORK = ROOT / "work"
TARGET = WORK / "translation/en/strings.en.json"
OUTPUT = WORK / "output" / ("GBT-" + VERSION + ".iso")
BOOT = 134976 * 2048
EBOOT = 48 * 2048
LENGTH = 1468597
GUNDAM = 36512 * 2048
FILESET = 21264 * 2048


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dump(p, data):
    p.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf8")


def read(p):
    return json.loads(p.read_text(encoding="utf8"))


def source():
    (path,) = ROOT.glob("*.iso")
    raw = path.read_bytes()
    if digest(raw) != SHA:
        raise ValueError("Unexpected disc revision or checksum")
    return path, raw


def extract(write):
    path, raw = source()
    iso = pycdlib.PyCdlib()
    iso.open(str(path))
    manifest = {}
    test = bytearray(raw)
    for parent, _, files in iso.walk(iso_path="/"):
        for name in files:
            key = parent.rstrip("/") + "/" + name
            r = iso.get_record(iso_path=key)
            x, n = r.extent_location() * 2048, r.data_length
            block = raw[x : x + n]
            assert len(block) == n
            test[x : x + n] = block
            manifest[key] = [x, n, digest(block)]
            if name in ["BOOT.BIN", "gundam.idx", "gundam.dat", "fileset.dat"]:
                if write:
                    (SRC / name).write_bytes(block)
    iso.close()
    assert test == raw
    print("Disc", SHA, len(manifest), "files, extent roundtrip identical")
    if write:
        dump(SRC / "disc.json", manifest)
    return raw[BOOT : BOOT + LENGTH]


def scan(b):
    for x in range(0xC1D70, 0xD1F48, 4):
        if x in (0xC80D0, 0xC8B48, 0xCBF1C) or 0xD0A08 <= x < 0xD1200:
            continue
        if (
            b[x] < 0x20
            or b[x] == 0x7F
            or (b[x - 1] and x not in (0xD1AB4, 0xD1C88, 0xD0A08, 0xD17F8, 0xC9CFC))
        ):
            continue
        y = b.index(0, x)
        for enc in ["utf8", "cp932"]:
            try:
                s = b[x:y].decode(enc)
            except:
                continue
            if any(ord(c) < 32 and c not in "\n\r\t" for c in s):
                continue
            if re.search("[ぁ-ヾ一-龠Ａ-Ｚ０-９！-／]", s):
                yield x, s, enc
                break
    for x in [*range(0xD4690, 0xD5700, 128), 0xEC3C0, 0xEC3E0, 0xEC42C, 0xD1370]:
        if b[x]:
            yield x, b[x : b.index(0, x)].decode("cp932"), "cp932"


def word(b, p):
    return struct.unpack_from("<I", b, p)[0]


def cstr(b, p):
    return bytes(b[p : b.index(0, p)])


def records(b):
    refs = collections.defaultdict(list)
    for start, size in [(0x15A0A0, 17824), (0x15E640, 22112)]:
        for loc, t in struct.iter_unpack("<II", b[start : start + size]):
            if t in (2, 258):
                p = loc + (0xD45C0 if t == 258 else 0x80)
                refs[word(b, p) + 128].append(p)
    missions = collections.defaultdict(list)
    for off in range(0xD8BD4, 0xDA154, 64):
        name = cstr(b, word(b, off + 8) + 128).decode()
        for j, role in [(0, "title"), (16, "objective"), (20, "briefing")]:
            missions[word(b, off + j) + 128].append(name + "." + role)
    result = {}
    for x, s, e in scan(b):
        group = next(
            group
            for end, group in [
                (0xC1E30, "rank"),
                (0xC1FA4, "location"),
                (0xC2BCC, "unit"),
                (0xC352C, "weapon"),
                (0xC59FC, "mission"),
                (0xC9D08, "network"),
                (0xCA010, "debug"),
                (0xCC600, "network"),
                (0xCD200, "storage"),
                (0xCDF00, "menu"),
                (0xCF000, "versus"),
                (0xCF190, "results"),
                (0xD0800, "mission_menu"),
                (0xD1000, "pause"),
                (0xD14B0, "prologue"),
                (0xD1800, "creation"),
                (0xD1AB4, "network"),
                (0xD4600, "storage"),
                (0xD5800, "pilot"),
                (0xEC500, "storage"),
            ]
            if x < end
        )
        if x == 0xC9CFC:
            group = "debug"
        if x in (0xD1AB4, 0xD1ABC):
            group = "faction"
        raw = cstr(b, x)
        assert raw == s.encode(e)
        size = (len(raw) + 4) & ~3
        if group == "pilot":
            size = 32
        assert not any(b[x + len(raw) : x + size])
        assert not any(refs.get(y) for y in range(x + 1, x + size))
        result[f"{x:06X}"] = dict(
            offset=x,
            jp=s,
            encoding=e,
            group=group,
            sha=digest(raw),
            capacity=size,
            refs=refs[x],
            contexts=missions[x],
            tokens=tokens(s),
        )
    assert sum(len(r["contexts"]) for r in result.values()) == 258
    return result


def tokens(s):
    return re.findall(r"%[-+0-9.]*[ds%]|×:", s)


def metric(c):
    if c in " !'.,:;ilI|":
        return 6
    if c in "fjrt()[-]":
        return 8
    if c in "MWmw@%":
        return 13
    if c.isupper():
        return 11
    return 10


def vwf(b, table):
    # MIPS segment 0 offsets. Keep both R_MIPS_HI16/LO16 pairs live.
    def op(p, x):
        struct.pack_into("<I", b, p + 128, x)

    addr = table - 128
    b[table : table + 96] = bytes(metric(chr(c)) for c in range(32, 128))
    # s0 is sign-extended. Only printable ASCII goes through the new lookup.
    op(0x46090, 0x2603FFE0)  # addiu v1,s0,-32
    op(0x46094, 0x2C620060)  # sltiu v0,v1,96
    for p in range(0x46098, 0x460AC, 4):
        op(p, 0)
    op(0x460AC, 0x10400010)  # beqz v0,460f0
    op(0x460B4, 0)
    op(0x460B8, 0x3C020000 | ((addr + 0x8000) >> 16))
    op(0x460BC, 0x00431021)  # addu v0,v0,v1
    op(0x460C0, 0)
    op(0x460C4, 0x90420000 | (addr & 65535))  # lbu v0,lo(v0)
    op(0x460C8, 0x00520018)  # mult v0,s2
    op(0x460CC, 0x00003012)  # mflo a2
    op(0x460D0, 0x24C60008)
    op(0x460D4, 0x00063103)  # sra a2,a2,4
    for p in (0x460E0, 0x460E4, 0x460E8):
        op(p, 0)


def width(s, size=14):
    return max(
        sum(
            ((size * metric(c) + 8) // 16 - 1) if ord(c) < 128 else size - 1
            for c in line
        )
        for line in s.split("\n")
    )


def build(b, rs, tr):
    assert set(rs) == set(tr), set(rs) ^ set(tr)
    buf = bytearray(b)
    holes = []
    pending = {}
    locations = {}
    for key, r in rs.items():
        x, n = r["offset"], r["capacity"]
        line = tr[key]["en"]
        if tr[key]["sha"] != r["sha"]:
            raise ValueError("Source changed " + key)
        if (
            not line
            or tokens(line) != r["tokens"]
            or re.search(r"[^\x20-\x7e\n×]", line)
        ):
            raise ValueError((key, line))
        data = line.encode(r["encoding"]) + b"\0"
        buf[x : x + n] = bytes(n)
        if r["refs"]:
            if holes and holes[-1][1] == x:
                holes[-1][1] += n
            else:
                holes.append([x, x + n])
            pending[key] = data
        else:
            if len(data) > n:
                raise ValueError((key, line, len(data), n))
            buf[x : x + len(data)] = data
            locations[key] = x

    def alloc(n):
        pairs = [
            (end - start, j) for j, (start, end) in enumerate(holes) if end - start >= n
        ]
        if not pairs:
            raise ValueError(("no room", n, sum(y - x for x, y in holes)))
        _, j = min(pairs)
        p = holes[j][0]
        holes[j][0] += n
        return p

    table = alloc(96)
    vwf(buf, table)
    shared = {}
    for key, data in sorted(pending.items(), key=lambda item: -len(item[1])):
        if data not in shared:
            p = alloc(len(data))
            buf[p : p + len(data)] = data
            shared[data] = p
        p = shared[data]
        locations[key] = p
        for loc in rs[key]["refs"]:
            struct.pack_into("<I", buf, loc, p - 128)
    assert len(buf) == len(b)
    print("VWF", hex(table), "pool free", sum(y - x for x, y in holes), "bytes")
    verify(buf, rs, tr, locations)
    return buf, locations


def verify(buf, rs, tr, locs):
    for key, r in rs.items():
        p = locs[key]
        assert 0xC1D70 <= p < 0x10E298
        assert all(word(buf, j) + 128 == p for j in r["refs"])
        assert cstr(buf, p).decode(r["encoding"]) == tr[key]["en"], key
    print(
        "Verified",
        len(rs),
        "records,",
        sum(len(r["refs"]) for r in rs.values()),
        "references",
    )


def archive_inventory(write):
    from assets import sets

    d = (SRC / "gundam.dat").read_bytes()
    f = (SRC / "fileset.dat").read_bytes()
    i = (SRC / "gundam.idx").read_bytes()
    files = {}
    events = {}
    for k, p, x, l in catalog(i):
        assert 0 <= x <= len(d) - l and p not in files
        files[p] = dict(id=k, offset=x, size=l, sets=[])
        if p.endswith(".fes"):
            a = d[x : x + l]
            assert a.startswith(b"FES 1.11")
            start = struct.unpack_from("<H", a, 18)[0]
            assert start < l
            events[p] = [
                dict(offset=start + m.start(), jp=m[0].decode("cp932"))
                for m in re.finditer(rb"[^\0]+", a[start:])
                if not m[0].isascii()
            ]
    for name, p, loc, x, l, n in sets(f):
        assert files[p]["size"] == l, (name, p)
        files[p]["sets"].append([name, loc, x, n])
    print(
        len(files),
        "assets,",
        len(events),
        "events,",
        sum(map(len, events.values())),
        "non-ASCII event strings",
    )
    if write:
        dump(SRC / "inventory.json", files)
        dump(SRC / "events.json", events)


def run():
    import labels

    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    write = "--write" in sys.argv
    if cmd == "extract":
        b = extract(write)
        rs = records(b)
        print(len(rs), "strings", list(rs)[:3])
        if write:
            dump(SRC / "records.json", rs)
            archive_inventory(True)
        return
    b = (SRC / "BOOT.BIN").read_bytes()
    rs = records(b)
    tr = read(TARGET)
    if cmd == "find":
        query = sys.argv[2].lower()
        for k, r in rs.items():
            if query in (" ".join([k, r["jp"], tr[k]["en"]] + r["contexts"])).lower():
                print(k, r["group"], r["contexts"], tr[k]["en"], r["refs"])
        return
    buf, locs = build(b, rs, tr)
    if cmd == "check":
        archive_inventory(False)
        print(collections.Counter(v["group"] for v in rs.values()))
        return
    if cmd not in ["build", "patch", "verify"]:
        raise ValueError(cmd)
    path, raw = source()
    assert b == raw[BOOT : BOOT + LENGTH]
    changes = {EBOOT: buf}
    from endings import layout, translate

    for name in ("ed_efsf", "ed_zeon"):
        start, length, sha = read(SRC / "disc.json")[
            "/PSP_GAME/USRDIR/data/movie/" + name + ".pmf"
        ]
        original = raw[start : start + length]
        assert digest(original) == sha
        if cmd == "build" and write:
            translate(name, original, True)
        video = (SRC / (name + ".en.pmf")).read_bytes()
        packets, _, _, _, fields, groups = layout(original)
        new = layout(video)
        assert new[0] == packets and new[-1] == groups
        control = bytearray(video)
        for x, y, _ in packets:
            control[x:y] = original[x:y]
        for p in fields:
            control[p : p + 2] = original[p : p + 2]
        assert control == original, "non-video PSMF data changed"
        changes[start] = video
    # SFO title has 128 reserved bytes. Keep DISC_ID and all other metadata.
    sfo, size, _ = read(SRC / "disc.json")["/PSP_GAME/PARAM.SFO"]
    title = tr["0D1ED8"]["en"].encode("utf8") + b"\0"
    assert size == 472 and len(title) <= 128 and word(raw, sfo + 20 + 9 * 16 + 8) == 128
    changes[sfo + 20 + 9 * 16 + 4] = struct.pack("<I", len(title))
    changes[sfo + size - 128] = title.ljust(128, b"\0")
    for name, parts in labels.patches(rs, tr, write).items():
        base = {"gundam.dat": GUNDAM, "fileset.dat": FILESET}[name]
        original = (SRC / name).read_bytes()
        assert raw[base : base + len(original)] == original
        for pos, v in parts.items():
            assert pos + len(v) <= len(original)
            changes[base + pos] = v
    expected = bytearray(raw)
    end = 0
    for pos, v in sorted(changes.items()):
        assert pos >= end
        end = pos + len(v)
        expected[pos:end] = v
    print(
        "Example placements",
        [(k, hex(locs[k]), tr[k]["en"]) for k in ["0C3580", "0D14CC"]],
    )
    print(OUTPUT, digest(expected))
    if cmd == "build":
        if not write:
            return
        temp = OUTPUT.with_suffix(".tmp")
        temp.write_bytes(expected)
        os.replace(temp, OUTPUT)
        dump(SRC / "placements.json", locs)
    actual = OUTPUT.read_bytes()
    if actual != expected:
        raise ValueError("ISO differs from rebuild")
    verify(actual[EBOOT : EBOOT + LENGTH], rs, tr, locs)
    assert actual[BOOT : BOOT + LENGTH] == b
    print("All archive writes verified, unrelated bytes identical")
    if cmd == "patch":
        delta = OUTPUT.with_suffix(".xdelta")
        if not write:
            print("Would encode and apply", delta)
            return
        exe = WORK / "bin/xdelta3.exe"
        # Omit xdelta's application header so local paths stay private.
        subprocess.run([exe, "-f", "-e", "-A", "-s", path, OUTPUT, delta], check=True)
        check = subprocess.run(
            [exe, "-d", "-c", "-s", path, delta], stdout=subprocess.PIPE, check=True
        ).stdout
        if check != actual:
            raise ValueError("patch did not roundtrip")
        print(
            "xdelta reapplication verified",
            delta.stat().st_size,
            digest(delta.read_bytes()),
        )


if __name__ == "__main__":
    run()
