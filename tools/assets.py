"""ULJS00025 PIDX, FSTS, RAIC LZSS and PSP GIM resource inspection."""

import struct, collections, sys, json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "work/source"


def catalog(i):
    assert i[:4] == b"PIDX"
    count, base = struct.unpack_from("<I", i, 16)[0], struct.unpack_from("<I", i, 32)[0]
    dirs = {0: ""}
    for k in range(count):
        a, n, c, x, l, v = struct.unpack_from("<6I", i, 112 + k * 24)
        path = dirs[k] + i[base + n : base + n + 128].split(b"\0")[0].decode("cp932")
        if a:
            assert a == 1 and x + c <= count
            for j in range(x, x + c):
                dirs[j] = path + "/"
        else:
            yield k, path, x, l


def sets(f):
    for j in range(124):
        n, _, x, l, c = struct.unpack_from("<5I", f, 0x244 + j * 20)
        name = f[0xBF4 + n : 0xBF4 + n + 80].split(b"\0")[0].decode()
        assert f[x : x + 4] == b"FSTS" and x + l <= len(f)
        count, index, base = struct.unpack_from("<3I", f, x + 4)
        assert count == c
        for z in range(count):
            pos = x + index + 16 * z
            a, y, size, packed = struct.unpack_from("<4I", f, pos)
            path = f[x + base + a : x + base + a + 128].split(b"\0")[0].decode("cp932")
            assert y + packed <= l
            yield name, path, pos, x + y, size, packed


def unpack(a):
    data = bytearray(4096)
    q = 0xFEE
    result = bytearray()
    p = 8
    while p < len(a):
        m = a[p] ^ 114
        p += 1
        for k in range(8):
            if p >= len(a):
                break
            v = a[p] ^ 114
            p += 1
            if m & (1 << k):
                group = [v]
            else:
                h = a[p] ^ 114
                p += 1
                start = (h & 240) * 16 + v
                group = (data[(start + j) & 4095] for j in range((h & 15) + 3))
            for c in group:
                data[q] = c
                q = (q + 1) & 4095
                result.append(c)
    return result


def pack(raw):
    out = bytearray(b" 3;1" + struct.pack("<I", len(raw)))
    lookup = collections.defaultdict(collections.deque)
    p = 0
    while p < len(raw):
        q = len(out)
        out.append(114)
        for k in range(8):
            if p >= len(raw):
                break
            best = 2
            start = 0
            hits = lookup[raw[p : p + 3]]
            while hits and hits[0] < p - 4096:
                hits.popleft()
            limit = min(18, len(raw) - p)
            for hit in reversed(hits):
                n = 3
                while n < limit and raw[p + n] == raw[hit + n]:
                    n += 1
                if n > best:
                    best = n
                    start = (hit + 0xFEE) & 4095
                if best == limit:
                    break
            if best > 2 and limit >= 3:
                out.extend(((start & 255) ^ 114, ((start >> 4) & 240 | best - 3) ^ 114))
            else:
                out[q] ^= 1 << k
                out.append(raw[p] ^ 114)
                best = 1
            for j in range(p, p + best):
                lookup[raw[j : j + 3]].append(j)
            p += best
    return bytes(out)


class Gim:
    def __init__(self, g):
        assert g.startswith(b"MIG.")
        self.raw = g
        second = 48 + struct.unpack_from("<I", g, 52)[0]
        pic, pal = (48, second) if g[48] == 4 else (second, 48)
        assert g[pic] == 4 and g[pal] == 5
        fmt, sw, w, h = struct.unpack_from("<4H", g, pic + 20)
        assert fmt in [4, 5]
        self.sw, self.w, self.h, self.n = sw, w, h, 2 if fmt == 4 else 1
        self.pitch = ((w + self.n * 16 - 1) // (self.n * 16)) * 16
        self.rows = ((h + 7) // 8) * 8 if sw else h
        self.start = pic + 80
        self.end = self.start + self.pitch * self.rows
        assert self.end <= pic + struct.unpack_from("<I", g, pic + 4)[0]
        count = 16 if fmt == 4 else 256
        if g[pal + 20] == 1:
            rgba = np.frombuffer(g, "<u2", count, pal + 80)
            self.colors = np.stack(
                [((rgba >> n) & 31) * 255 // 31 for n in (0, 5, 10)]
                + [(rgba >> 15) * 255],
                axis=1,
            ).astype(np.uint8)
        else:
            assert g[pal + 20] == 3
            self.colors = np.frombuffer(g, np.uint8, 4 * count, pal + 80).reshape(-1, 4)

    def indices(self):
        x = np.frombuffer(self.raw[self.start : self.end], np.uint8)
        if self.sw:
            x = x.reshape(-1, self.pitch // 16, 8, 16).transpose(0, 2, 1, 3)
        x = x.reshape(self.rows, -1)
        if self.n == 2:
            x = np.stack([x & 15, x >> 4], 2).reshape(self.rows, -1)
        return x[: self.h, : self.w]

    def encode(self, indices):
        x = np.zeros((self.rows, self.pitch * self.n), np.uint8)
        x[: self.h, : self.w] = indices
        if self.n == 2:
            x = x[:, ::2] | (x[:, 1::2] << 4)
        if self.sw:
            x = x.reshape(-1, 8, self.pitch // 16, 16).transpose(0, 2, 1, 3)
        assert len(x.tobytes()) == self.end - self.start
        return self.raw[: self.start] + x.tobytes() + self.raw[self.end :]


def inspect(ids, write=False):
    from PIL import Image, ImageDraw

    cat = list(catalog((SRC / "gundam.idx").read_bytes()))
    d = (SRC / "gundam.dat").read_bytes()
    rows = []
    x = y = h = 0
    for k, path, p, l in cat:
        if not path.endswith(".gim") or k not in ids:
            continue
        try:
            g = Gim(d[p : p + l])
        except AssertionError:
            print("unsupported", k)
            continue
        w = g.w + 48
        if x + w > 1080:
            x = 0
            y += h + 5
            h = 0
        rows.append((x, y, k, g))
        x += w
        h = max(h, g.h, 12)
    print(len(rows), "textures", 1080, y + h)
    if write:
        sheet = Image.new("RGB", (1080, y + h), (44, 58, 72))
        for x, y, k, g in rows:
            ImageDraw.Draw(sheet).text((x, y), str(k), fill="orange")
            tile = Image.fromarray(g.colors[g.indices()])
            sheet.paste(tile, (x + 40, y), tile)
        sheet.save(SRC / f"sheet-{min(ids)}.png")


if __name__ == "__main__":
    inspect(
        set(range(int(sys.argv[1]), int(sys.argv[2])))
        - {int(j) for j in sys.argv[3:] if j.isdigit()},
        "--write" in sys.argv,
    )
