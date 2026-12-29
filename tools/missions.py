"""Capture and check both mission text panels in a fixed Zeon menu context."""

import argparse
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image

from gbt import ROOT, SRC, TARGET, WORK, dump, read, records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    parser.add_argument("--check", type=Path, help="existing capture directory")
    parser.add_argument("--write", action="store_true", help="write English-only index")
    options = parser.parse_args()
    tr = read(TARGET)
    rs = records((SRC / "BOOT.BIN").read_bytes())
    contexts = {ctx: k for k, r in rs.items() for ctx in r["contexts"]}
    origin = "mz_04"
    codes = [origin] + sorted({c.split(".")[0] for c in contexts} - {origin})
    assert len(codes) == 86
    actions = []
    panels = {}
    for kind, state, box in [
        ("briefing", "v011_zeon_list", (232, 180, 470, 218)),
        ("objective", "v011_zeon_sortie", (248, 175, 477, 212)),
    ]:
        actions.append("load:" + state)
        for code in codes:
            if code != origin:
                actions.append("preview:" + origin + "-" + code)
            duration = "18" if code == origin else "6"
            file = f"{len(actions):02}-{duration}.png"
            actions.append(duration)
            context = code + "." + kind
            key = contexts[context]
            panels[context] = dict(id=key, file=file, box=box, text=tr[key]["en"])
    print(len(panels), "panels. Example", panels["me_10.briefing"])
    folder = options.check
    if options.capture:
        if folder:
            parser.error("Choose capture or check")
        before = set((WORK / "ui").iterdir())
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "tools/headless.py"),
                "--patched",
                "--run",
                *actions,
            ],
            check=True,
        )
        (folder,) = set((WORK / "ui").iterdir()) - before
    if not folder:
        return
    for kind in ("briefing", "objective"):
        masks = {}
        unique = {}
        for context, row in panels.items():
            if not context.endswith("." + kind):
                continue
            with Image.open(folder / row["file"]) as im:
                assert im.size == (480, 270)
                data = np.asarray(im.crop(row["box"])).min(axis=-1) > 185
            ys, xs = np.nonzero(data)
            if (
                not len(xs)
                or xs.min() == 0
                or ys.min() == 0
                or (xs.max() >= data.shape[1] - 1 or ys.max() >= data.shape[0] - 1)
            ):
                raise ValueError(("empty or touching panel edge", context))
            row["ink_xywh"] = list(
                map(
                    int,
                    (
                        xs.min() + row["box"][0],
                        ys.min() + row["box"][1],
                        np.ptp(xs) + 1,
                        np.ptp(ys) + 1,
                    ),
                )
            )
            mask = data.tobytes()
            assert masks.setdefault(mask, row["text"]) == row["text"], context
            assert unique.setdefault(row["text"], mask) == mask, context
        print(kind, len(unique), "distinct strings and matching distinct masks")
    if options.write:
        dump(folder / "panels.json", panels)


if __name__ == "__main__":
    main()
