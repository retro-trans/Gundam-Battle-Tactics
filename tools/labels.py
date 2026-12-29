"""Compile localized text to PSP palette indices, preserving native GIM metadata."""

from assets import *
import base64, subprocess


def labels(rs, tr, idx):
    texts = {
        int(k): v
        for k, v in json.loads(
            (ROOT / "work/translation/en/labels.en.json").read_text()
        ).items()
    }
    titles = {
        name.split(".")[0]: tr[key]["en"]
        for key, r in rs.items()
        for name in r["contexts"]
        if name.endswith(".title")
    }
    for k, p, _, _ in catalog(idx):
        if 1587 <= k < 1673 or 1908 <= k < 1980:
            code = Path(p).stem[3:]
            if code in titles and not 1939 <= k <= 1948:
                texts[k] = titles[code]
            assert k in texts, (k, code)
    return texts


def jobs(texts, cat, d):
    for k, text in sorted(texts.items()):
        p, x, n = cat[k]
        g = Gim(d[x : x + n])
        w, h = g.w, g.h
        left, top, right, bottom = 0, 0, w, h
        if k in [1481, 1482, 1483, 1484, 1485]:
            left, top, right, bottom = 3, 2, w - 3, h - 2
        if k == 1503:
            top = 42
        if k == 1778:
            left, top, right, bottom = 4, 3, w - 4, h - 3
        if k == 2016:
            left, top, right, bottom = 1, 1, 71, 17
        if k == 2090:
            left, top, right, bottom = 10, 6, w - 10, h - 8
        if k in [2105, 2118, 2127, 2130]:
            bottom = h - 11
        if k == 2142:
            left, top, right, bottom = 2, 1, w - 2, h - 1
        if k == 2149:
            left = 100
        if k == 3200:
            left, top, right, bottom = 18, 15, w - 18, 104
        if k == 3300:
            left, top, right, bottom = 18, 23, w - 18, 80
        # Fixed text rectangles in the original development slideshow.
        boxes = {
            6376: [(255, 27, 120, 24), (12, 238, 456, 25)],
            6379: [(314, 24, 118, 20), (314, 53, 122, 20)],
            6382: [(41, 47, 330, 17), (41, 64, 330, 17), (210, 81, 161, 11)],
        }
        if k in boxes:
            for box, line in zip(boxes[k], text.split("/"), strict=True):
                yield (k, *box, 1 if box[-1] <= 17 else 3, line)
            continue
        lines = text.split("/")
        for j, line in enumerate(lines):
            y = top + (bottom - top) * j // len(lines)
            height = (bottom - top) // len(lines)
            pad = 1 if height <= 12 else 2 if height <= 20 else 4
            if 1838 <= k <= 1846:
                # Replace both lines of each bilingual rank with one centered label.
                pad = 7
            if 1587 <= k < 1673:
                pad = 12
            yield (k, left, y, right - left, height, pad, line)


def encode(texts, cat, d):
    tasks = list(jobs(texts, cat, d))
    request = "".join(f"{w-2*pad}\t{h-2*pad}\t{s}\n" for k, x, y, w, h, pad, s in tasks)
    masks = subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(ROOT / "tools/type.ps1")],
        input=request.encode("ascii"),
        stdout=subprocess.PIPE,
        check=True,
    ).stdout.splitlines()
    assert len(masks) == len(tasks)
    edits = {}
    for (k, x, y, w, h, pad, s), mask in zip(tasks, masks):
        if k not in edits:
            p, off, n = cat[k]
            g = Gim(d[off : off + n])
            indices = g.indices().copy()
        a = np.zeros((h, w), np.uint8)
        a[pad:-pad, pad:-pad] = np.frombuffer(base64.b64decode(mask), np.uint8).reshape(
            h - pad * 2, w - pad * 2
        )
        # Match in premultiplied RGBA so transparent black and transparent white are equivalent.
        pal = g.colors.astype(np.float32)
        pal[:, :3] *= pal[:, 3:4] / 255.0
        bg = np.argmin(pal[:, 3])
        if 1481 <= k <= 1485 or k == 1778:
            bg = collections.Counter(indices[y : y + h, x : x + w].ravel()).most_common(
                1
            )[0][0]
        if k in (2105, 2118, 2127, 2130):
            bg = np.argmin(np.sum(pal[:, :3], axis=1))
        t = np.arange(256)[:, None] / 255.0
        targets = pal[bg] * (1 - t) + 255 * t
        mapping = ((targets[:, None, :] - pal) ** 2).sum(axis=2).argmin(axis=1)
        indices[y : y + h, x : x + w] = mapping[a]
        new = g.encode(indices)
        assert np.array_equal(Gim(new).indices(), indices) and len(new) == n
        edits[k] = new
    return edits


def patches(rs, tr, preview=False):
    i = (SRC / "gundam.idx").read_bytes()
    d = (SRC / "gundam.dat").read_bytes()
    f = (SRC / "fileset.dat").read_bytes()
    cat = {k: (p, x, n) for k, p, x, n in catalog(i)}
    texts = labels(rs, tr, i)
    edits = encode(texts, cat, d)
    import hashlib

    event = json.loads((ROOT / "work/translation/en/events.en.json").read_text())[
        "me_70:3C60"
    ]
    p, x, n = cat[3140]
    assert p.endswith("me_70.fes")
    fes = d[x : x + n]
    assert hashlib.sha256(fes[15456:15484]).hexdigest() == event["sha"]
    value = event["en"].encode("ascii")
    assert len(value) == 28 and b"\0" not in value
    edits[3140] = fes[:15456] + value + fes[15484:]
    paths = {cat[k][0]: k for k in edits}
    out = {"gundam.dat": {}, "fileset.dat": {}}
    for k, data in edits.items():
        out["gundam.dat"][cat[k][1]] = data
    copies = collections.Counter()
    for name, p, loc, x, size, n in sets(f):
        if p not in paths:
            continue
        k = paths[p]
        copies[k] += 1
        _, y, l = cat[k]
        assert l == size and unpack(f[x : x + n]) == d[y : y + l], (name, p)
        encoded = pack(edits[k])
        limit = (n + 2047) & ~2047
        if len(encoded) > limit:
            raise ValueError((name, p, k, len(encoded), limit))
        assert unpack(encoded) == edits[k]
        assert not any(f[x + n : x + limit])
        out["fileset.dat"][x] = encoded.ljust(limit, b"\0")
        out["fileset.dat"][loc + 12] = struct.pack("<I", len(encoded))
    print(len(texts), "GIMs, 1 FES,", sum(copies.values()), "packed copies checked")
    if preview:
        meta = {}
        for k, s in texts.items():
            p, x, n = cat[k]
            g = Gim(edits[k])
            meta[k] = dict(path=p, width=g.w, height=g.h, text=s, copies=copies[k])
        (SRC / "graphics.json").write_text(json.dumps(meta, indent=1))
    return out
