"""Translate text in ULJS00025 PSMF video. Keep original audio and sector layout."""

import re, struct, subprocess, json, sys, io, bisect
from pathlib import Path
import av
from gbt import SRC, ROOT, read, digest


def video(d):
    for n in range(2048, len(d), 2048):
        assert d[n : n + 4] == b"\0\0\1\xba"
        j = n + 14 + (d[n + 13] & 7)
        while j < n + 2048 - 6:
            if d[j : j + 3] != b"\0\0\1":
                break
            kind = d[j + 3]
            end = j + 6 + int.from_bytes(d[j + 4 : j + 6], "big")
            if kind == 224:
                yield j + 9 + d[j + 8], end, bool(d[j + 7] & 128)
            j = end


def layout(d):
    packets = list(video(d))
    ps = b"".join(d[x:y] for x, y, z in packets)
    aus = [m.start() for m in re.finditer(b"\0\0\0\1\x09", ps)] + [len(ps)]
    keys = []
    fields = []
    groups = []
    pos = 0
    for n in range(2048, len(d), 2048):
        if d[n + 17] != 187:
            continue
        assert d[n + 32 : n + 36] == b"\0\0\1\xbf"
        keys.append(len(fields))
        for j in range(d[n + 55]):
            fields.append(n + 58 + j * 4)
    assert len(fields) == len(aus) - 1 == 2165
    for j, p in enumerate(fields):
        assert int.from_bytes(d[p : p + 2], "big") == aus[j + 1] - aus[j]
    for x, y, z in packets:
        if z:
            groups.append((bisect.bisect_left(aus, pos), pos))
        pos += y - x
    groups.append((len(aus) - 1, len(ps)))
    return packets, ps, aus, keys, fields, groups


def subtitles(name):
    tr = read(ROOT / "work/translation/en/endings.en.json")
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 480
PlayResY: 272
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Text,Arial,16,&H00FFFFFF,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = []

    def line(code, content, t="0:00:20.00,0:01:09.00", layer=1):
        rows.append(f"Dialogue: {layer},{t},Text,,0,0,0,,{{{code}}}{content}")

    def scroll(x, base, frame):
        y = base + (frame - 600 / 1.001) * 1.57
        return f"\\move({x},{y:.2f},{x},{y-1470*1.57/1.001:.2f})"

    def box(w, h):
        return f"m 0 0 l {w} 0 {w} {h} 0 {h} 0 0"

    panel = r"\an7\1c&H21150D&\p1"
    gold = r"\b1\1c&H90DBFF&"
    intro = "0:00:01.20,0:00:16.65"
    line(r"\pos(0,31)" + panel, box(480, 205), intro, 0)
    line(
        r"\pos(240,53)\fs14\fsp2" + gold,
        "EARTH FEDERATION" if name == "ed_efsf" else "PRINCIPALITY OF ZEON",
        intro,
    )
    for j, s in enumerate(tr[name]):
        if s:
            line(f"\\pos(240,{81+j*16})\\fs16", s, intro)
    line(scroll(70, 145, 680) + panel, box(230, 1671), layer=0)

    def group(title, frame, y, texts):
        line(scroll(185, y - 33.7, frame) + gold, title)
        for j, s in texts.items():
            if s:
                line(scroll(285, y + int(j) * 16.85, frame) + r"\an6", s)

    group("VOICE CAST", 800, 12, dict(enumerate(tr["cast"])))
    group("STAFF", 1160, 20, tr["staff"])
    group("GAME STAFF", 1400, 23, tr["game"])
    # The original roll slows down for the company logos. Keep its copyright line visible.
    for a, b, sy, ey in [
        ("0:00:55.00", "0:01:00.30", 339, 89),
        ("0:01:00.30", "0:01:08.00", 89, -176),
    ]:

        def move(x, dy):
            return f"\\move({x},{sy+dy:.1f},{x},{ey+dy:.1f})"

        line(move(70, -21) + panel, box(340, 190), a + "," + b, 0)
        for j, s in enumerate(tr["companies"]):
            if s:
                line(
                    move(240, j * 16.85) + (gold if j in (0, 7) else ""), s, a + "," + b
                )
    return head + "\n".join(rows) + "\n"


def encode(ps, keys, ass, crf):
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-f",
        "h264",
        "-framerate",
        "30000/1001",
        "-i",
        "pipe:0",
        "-vf",
        "setpts=N*1001/30000/TB,ass=" + ass,
        "-pix_fmt",
        "yuv420p",
        "-c:v",
        "libx264",
        "-profile:v",
        "main",
        "-level",
        "2.1",
        "-bf",
        "0",
        "-refs",
        "1",
        "-threads",
        "2",
        "-x264-params",
        "scenecut=0:aud=1:repeat-headers=1:weightp=0:nal-hrd=vbr:vbv-maxrate=4000:vbv-bufsize=4000",
        "-crf",
        str(crf),
        "-force_key_frames",
        ",".join(str(i * 1001 / 30000) for i in keys),
        "-f",
        "h264",
        "pipe:1",
    ]
    raw = subprocess.run(
        cmd, cwd=SRC, input=ps, stdout=subprocess.PIPE, check=True
    ).stdout
    offsets = [m.start() for m in re.finditer(b"\0\0\0\1\x09", raw)] + [len(raw)]
    assert len(offsets) == 2166, len(offsets)
    frames = [raw[x:y] for x, y in zip(offsets, offsets[1:])]
    assert all(b"\0\0\0\1\x67" in frames[k] for k in keys)
    return frames


def translate(name, d, write):
    packets, ps, aus, keys, fields, groups = layout(d)
    print(name, len(packets), "packets", len(keys), "GOPs", len(fields), "frames")
    ass = subtitles(name)
    if not write:
        print(ass.splitlines()[12:15])
        return
    (SRC / (name + ".ass")).write_text(ass, encoding="utf8")
    output = [ps[x:y] for x, y in zip(aus, aus[1:])]
    todo = set(range(len(keys)))
    keys.append(len(fields))
    for crf in [18, 22, 26, 30, 34, 38]:
        frames = encode(ps, keys[:-1], name + ".ass", crf)
        for k in sorted(todo):
            start, stop = keys[k : k + 2]
            g = [(j, x) for j, x in groups if start <= j <= stop]
            assert g[0] == (start, aus[start]) and g[-1] == (stop, aus[stop])
            padded = []
            for (a, x), (b, y) in zip(g, g[1:]):
                room = y - x - sum(map(len, frames[a:b]))
                if room < 6 * (b - a):
                    break
                for j in range(a, b):
                    n = room // (b - j)
                    room -= n
                    padded.append(
                        frames[j] + b"\0\0\0\1\x0c" + b"\xff" * (n - 6) + b"\x80"
                    )
            else:
                assert len(padded) == stop - start
                output[start:stop] = padded
                todo.remove(k)
        print("CRF", crf, "pending", sorted(todo))
        if not todo:
            break
    if todo:
        raise ValueError(todo)
    result = bytearray(d)
    stream = b"".join(output)
    assert len(stream) == len(ps)
    for p, frame in zip(fields, output):
        struct.pack_into(">H", result, p, len(frame))
    pos = 0
    for x, y, z in packets:
        result[x:y] = stream[pos : pos + y - x]
        pos += y - x
    assert layout(result)[-1] == groups
    count = 0
    with av.open(io.BytesIO(result[2048:]), format="mpeg") as c:
        for j, f in enumerate(c.decode(video=0)):
            if j in (
                15,
                40,
                100,
                490,
                550,
                650,
                800,
                1000,
                1120,
                1250,
                1450,
                1660,
                1740,
                1850,
                1930,
                2010,
            ):
                f.to_image().save(SRC / f"sheet-{name}_en{j}.png")
            count += 1
    assert count == 2165, count
    (SRC / (name + ".en.pmf")).write_bytes(result)
    print(name, digest(result))


if __name__ == "__main__":
    from gbt import source

    _, raw = source()
    for name in ("ed_efsf", "ed_zeon"):
        off, n, sha = read(SRC / "disc.json")[
            "/PSP_GAME/USRDIR/data/movie/" + name + ".pmf"
        ]
        d = raw[off : off + n]
        assert digest(d) == sha
        translate(name, d, "--write" in sys.argv)
