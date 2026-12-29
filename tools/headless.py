"""Headless PPSSPP via libretro. Audio discarded at the frontend."""

from ctypes import *
from pathlib import Path
from PIL import Image
import sys, time

base = Path(__file__).resolve().parents[1]
core = base / "work/emulator/PPSSPP/ppsspp_libretro.dll"
run = None
if "--playtest" in sys.argv:
    run = (base / "work/playtests" / sys.argv[sys.argv.index("--playtest") + 1]).resolve()
    assert run.parent == base / "work/playtests" and "--movie" not in sys.argv
    core = run / "emulator/PPSSPP/ppsspp_libretro.dll"
if "--patched" in sys.argv:
    from gbt import OUTPUT

    path = OUTPUT
else:
    (path,) = base.glob("*.iso")
print(path, core)
if "--movie" in sys.argv:
    name = sys.argv[sys.argv.index("--movie") + 1]
    assert name in ("ed_efsf", "ed_zeon")
    print("Opening preview", name)
if "--run" not in sys.argv:
    sys.exit()
if "--movie" in sys.argv:
    import struct, atexit

    copy = bytearray(path.read_bytes())
    p = 59637 - 33
    assert copy[p + 33 : p + 39] == b"op.pmf"
    q = copy.index((name + ".pmf").encode(), p - 1024, p + 1024) - 33
    assert copy[q + 32] == len(name) + 4
    copy[p + 2 : p + 18] = copy[q + 2 : q + 18]
    if "--candidate" in sys.argv:
        payload = (base / "work/source" / (name + ".en.pmf")).read_bytes()
        block, n = struct.unpack_from("<I4xI", copy, q + 2)
        assert len(payload) == n
        copy[block * 2048 : block * 2048 + n] = payload
    path = base / "work/source" / ("preview-" + name + ".iso")
    with path.open("xb") as h:
        h.write(copy)
    atexit.register(path.unlink)
    del copy
out = run / "raw" if run else base / "work/ui" / time.strftime("%Y%m%d-%H%M%S")
out.mkdir(exist_ok=bool(run))
print(out)
dll = CDLL(str(core))
P, U, S = c_void_p, c_uint, c_size_t
env = {
    9: bytes(core.parent.parent),
    31: bytes(core.parent.parent / "save"),
    19: bytes(core.parent),
    6: b"GBT",
}
options = {
    b"ppsspp_software_rendering": b"enabled",
    b"ppsspp_backend": b"none",
    b"ppsspp_internal_resolution": b"480x272",
    b"ppsspp_enable_wlan": b"disabled",
}


@CFUNCTYPE(None, c_int, c_char_p, P, P)
def log(n, x, tag, msg):
    if n >= 2 and x == b"[%s] %s" and "--log" in sys.argv:
        print("log", string_at(tag), string_at(msg)[:180])


@CFUNCTYPE(c_bool, U, P)
def environment(cmd, data):
    cmd &= 0xFFFF
    if cmd in env:
        cast(data, POINTER(c_char_p))[0] = env[cmd]
    elif cmd == 27:
        cast(data, POINTER(P))[0] = cast(log, P)
    elif cmd == 15:
        key = cast(data, POINTER(c_char_p))[0]
        cast(data, POINTER(c_char_p))[1] = options.get(key)
        return key in options
    elif cmd == 10:
        print("pixel format", cast(data, POINTER(U))[0])
    elif cmd == 3:
        cast(data, POINTER(c_bool))[0] = True
    elif cmd in (11, 16, 35):
        pass
    elif cmd == 14:
        print("requested HW context", cast(data, POINTER(U))[0])
        return False
    else:
        return False
    return True


frame = None


@CFUNCTYPE(None, P, U, U, S)
def video(p, w, h, pitch):
    global frame
    if p and p != P(-1).value:
        frame = (string_at(p, pitch * h), w, h, pitch)


@CFUNCTYPE(S, P, S)
def batch(p, n):
    return n


@CFUNCTYPE(None, c_short, c_short)
def sample(l, r):
    pass


@CFUNCTYPE(None)
def poll():
    pass


mask = 0


@CFUNCTYPE(c_short, U, U, U, U)
def state(port, device, index, button):
    if device == 5 and not port and not index and button in (0, 1):
        return analog[button]
    if device != 1 or port:
        return 0
    return mask if button == 256 else int(bool(mask & (1 << button)))


analog = (0, 0)
for key, cb in [
    ("environment", environment),
    ("video_refresh", video),
    ("audio_sample", sample),
    ("audio_sample_batch", batch),
    ("input_poll", poll),
    ("input_state", state),
]:
    getattr(dll, "retro_set_" + key)(cb)
dll.retro_init()


class Game(Structure):
    _fields_ = [("path", c_char_p), ("data", P), ("size", S), ("meta", c_char_p)]


g = Game(bytes(path), None, 0, None)
dll.retro_load_game.restype = c_bool
if not dll.retro_load_game(byref(g)):
    sys.exit("load failed")
dll.retro_get_memory_data.restype = P
for t in range(3000):
    dll.retro_run()
    if frame and any(frame[0][::307]):
        break
    time.sleep(0.01)
ram = dll.retro_get_memory_data(2)
size = dll.retro_get_memory_size(2)
if t == 2999 or not ram or size != 33554432:
    sys.exit("boot or RAM unavailable")
print("startup", t, size)
states = core.parent.parent / "states"
states.mkdir(exist_ok=True)
dll.retro_serialize_size.restype = S
import re, zlib

def actions():
    if not run:
        yield from enumerate(sys.argv[sys.argv.index("--run") + 1 :])
        return
    logpath = run / "route.tsv"
    k = len(logpath.read_text().splitlines()) if logpath.exists() else 0
    with logpath.open("a", buffering=1) as route:
        ready = run / "ready"
        while True:
            pending = run / "ready.tmp"
            pending.write_text(str(k))
            pending.replace(ready)
            cmd = run / "input"
            while not cmd.exists():
                time.sleep(0.025)
            claimed = run / "current"
            while True:
                try:
                    cmd.replace(claimed)
                    break
                except PermissionError:
                    time.sleep(0.025)
            tokens = claimed.read_text().split()
            claimed.unlink()
            for token in tokens:
                route.write(f"{k:04}\t{path.name}\t{token}\n")
                if token == "quit":
                    return
                assert token != "ram" and not token.startswith("preview:")
                yield k, token
                k += 1


for k, action in actions():
    mask = 0
    if action == "ram":
        (base / "work/source" / f"{out.name}-{k}.ram").write_bytes(string_at(ram, size))
        continue
    if ":" in action:
        cmd, name = action.split(":", 1)
        if not re.fullmatch("[a-zA-Z_0-9-]+", name):
            raise ValueError(name)
        if cmd == "preview":
            # At a libretro frame boundary, redirect only the displayed objective and
            # briefing pointers. Never change an event flag, file ID, script or code.
            import struct
            from qa import addr, RAM
            from gbt import SRC, read, cstr, word

            b = (SRC / "BOOT.BIN").read_bytes()
            slots = {
                cstr(b, word(b, i + 8) + 128).decode(): i
                for i in range(0xD8BD4, 0xDA154, 64)
            }
            origin, dest = name.split("-")
            if "--patched" not in sys.argv:
                raise ValueError("Use matching patched build")
            placements = read(SRC / "placements.json")
            for i in (16, 20):
                src = slots[origin] + i
                tgt = slots[dest] + i
                p = ram + addr(src) - RAM
                target = addr(placements[f"{word(b,tgt)+128:06X}"])
                if c_uint.from_address(ram + addr(tgt) - RAM).value != target:
                    raise ValueError("Mismatched state")
                if c_uint.from_address(p).value not in [
                    addr(v) for v in placements.values()
                ]:
                    raise ValueError("Not a string pointer")
                print("preview", hex(addr(src)), hex(target))
                c_uint.from_address(p).value = target
            continue
        file = states / ((path.stem + "-" if run else "") + name + ".z")
        if cmd == "save":
            n = dll.retro_serialize_size()
            buf = create_string_buffer(n)
            if not dll.retro_serialize(buf, S(n)):
                raise RuntimeError("serialize")
            with file.open("xb") as f:
                f.write(zlib.compress(buf.raw, 1))
        elif cmd == "load":
            raw = zlib.decompress(file.read_bytes())
            if not dll.retro_unserialize(raw, S(len(raw))):
                raise RuntimeError("unserialize")
        else:
            raise ValueError(cmd)
        if cmd == "save" or not run:
            continue
        action = "2"
    if not action.isdigit():
        combo, hold, release = action.split("/") if "/" in action else (action, "6", "40")
        ax = ay = 0
        for key in combo.split("+"):
            if key in ("au", "ad", "al", "ar"):
                ax += int(key == "ar") - int(key == "al")
                ay += int(key == "ad") - int(key == "au")
            else:
                mask |= 1 << "cross square select start up down left right circle triangle l r".split().index(key)
        analog = (ax * 32767, ay * 32767)
        for _ in range(int(hold)):
            dll.retro_run()
        mask = 0
        analog = (0, 0)
    for _ in range(int(action) if action.isdigit() else int(release)):
        dll.retro_run()
    print(k, action, frame and frame[1:])
    if frame:
        buf, w, h, stride = frame
        Image.frombytes("RGB", (w, h), buf, "raw", "BGRX", stride).save(
            out / (f"{k:04}.png" if run else f"{k:02}-{action}.png")
        )
dll.retro_unload_game()
dll.retro_deinit()
