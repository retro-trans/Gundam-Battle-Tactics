# Debugging ULJS-00025

## Find and validate a record

Use the [build instructions](translation.md) first. The checkpoint names below refer to the 0.1.1 development run. Create your own states on the current build before using any state-dependent examples. Run commands in the project root with 64-bit Python 3.11. Keep checks enabled. Use `$env:PYTHONUTF8='1'` for multilingual terminals.

```powershell
py -3.11 tools/gbt.py find me_10
py -3.11 tools/gbt.py find 0C3580
py -3.11 tools/gbt.py find 'the prototype'
py -3.11 tools/gbt.py check
py -3.11 tools/assets.py 1908 1980
py -3.11 tools/assets.py 1908 1980 --write
py -3.11 tools/qa.py --state v011_zeon_sortie --write
```

Find accepts an ID, mission code or Japanese or English substring. The six-digit hex key is the original BOOT file offset. Join it across local `records.json`, English `strings.en.json`, `placements.json` and `layout.json` to inspect original bytes, capacity, encoding, known pointer sites, substitutions, mission roles and new addresses. The graphics inspector uses an inclusive start and exclusive end PIDX number. The example writes a local contact sheet of original mission title textures. [Graphics](../work/ui/graphics.json) lists English labels, dimensions and copy counts. [Screens](../work/ui/screens.json) maps visible regions to records.

## Portable test environment

The project uses PPSSPP through the in-process libretro API, software video, WLAN disabled and silent audio callbacks. Only one harness should run at a time. The process owns its core. It never attaches to another emulator or changes system sound. The local build is PPSSPP v2.0.2-92-g5116eb34. Core SHA-256 is `1f51651ba9b5aa85161f631104c8ebf01f977f22e1ee77906b4c878fff9aa8a6`. Keep this core with its states.

For a new setup, unpack [PPSSPP assets](https://buildbot.libretro.com/assets/system/PPSSPP.zip) under `work/emulator/` and put [the Windows x64 libretro core](https://buildbot.libretro.com/nightly/windows/x86_64/latest/ppsspp_libretro.dll.zip) at `work/emulator/PPSSPP/ppsspp_libretro.dll`. Create `work/emulator/save/`. The [libretro setup guide](https://docs.libretro.com/library/ppsspp/) describes the system assets. The latest download can change. Recheck serialization offsets and recreate local states if switching cores.

```powershell
py -3.11 tools/headless.py --patched
py -3.11 tools/headless.py --patched --run 750 start 150 start 90
py -3.11 tools/headless.py --patched --run load:v011_zeon_list 20 preview:mz_04-me_10 20 ram
py -3.11 tools/headless.py --patched --run load:v011_zeon_sortie 20 preview:mz_04-mz_61 20
py -3.11 tools/missions.py
py -3.11 tools/missions.py --capture --write
py -3.11 tools/missions.py --check work/ui/20261229-193200
```

Omit `--patched` to boot the source. Add `--log` before `--run` for core warnings. Numeric actions advance frames. Each button is held for six frames and released for 40. Supported inputs are cross, square, select, start, up, down, left, right, circle, triangle, l and r. Framebuffer captures go under `work/ui/YYYYMMDD-HHMMSS` with the zero-based action number. The tested core returns 480 × 270 at nominal 480 × 272. The `ram` action writes 32 MiB to the local source directory.

### Reproduce a fresh boot

The Federation command creates a pilot with a one-letter name. The Zeon command uses the existing ordinary memory-stick save. On a clean profile first create a Zeon pilot and save at the mission menu. For a new state set, append the desired `save:NAME` actions at the indicated screens. Saves use exclusive creation and cannot overwrite a prior state. Playing these sequences without state writes is repeatable on the test profile.

```powershell
py -3.11 tools/headless.py --patched --run 750 start 150 start 90 circle 90 circle 120 circle circle circle circle circle left left circle up up up up up up circle start circle circle left circle 210 circle 90 circle 60 circle 60 circle 60 left circle 30 80 90 180 180 start 40 down 40
py -3.11 tools/headless.py --patched --run 750 start 150 start 90 circle 60 down circle 120 circle 180 cross 120 circle 90 circle 120 circle 60 left circle 120 400 start 120 start 40 down 30
```

| State in work/emulator/states | Capture point |
|---|---|
| v011_zeon_list | After loading the Zeon pilot and selecting Mission, after action 15 in the second command |
| v011_zeon_sortie | After the next Circle and 120 frames |
| v011_zeon_pause | End of second command, Retry highlighted |
| v011_fed_battle | End of first command, GM in combat |

Earlier `v010_` checkpoints are local development evidence. The mission preview tool looks for the two Zeon selection states by the exact names above. Create them on the target build, with separate storage for each build. Recreate states after edits. They include the loaded program, so loading them cannot prove a new ISO booted.

### Preview endings

```powershell
py -3.11 tools/headless.py --patched --movie ed_efsf --run 850 3400 470 500 300 start 100
py -3.11 tools/headless.py --patched --movie ed_zeon --run 920 1600 1800 480 600 start 100
```

The harness redirects the opening movie's directory record to an ending on an exclusive temporary ISO under `work/source/`. It removes that copy on normal exit. The optional `--candidate` switch previews the matching cached English stream before rebuilding. Neither the supplied disc nor the output ISO is edited.

## PSP address and text layout notes

- Main RAM starts at `08000000`, module at `08804000`. Convert a BOOT file offset using `qa.addr`. Subtract `80` hex for segment 0, or `B0` hex from file position `D45C0` onward, then add the module base for the mapped data studied here. The state reader checks game ID, Memory tag at byte 77 and RAM size. RAM begins at byte 109 and the 2 MiB VRAM dump at byte 113 plus 32 MiB after zlib decompression.
- Mission records start at BOOT `D8BD4` with a 64-byte stride. Byte offsets 0, 4, 8, 16 and 20 hold the title, original English subtitle, mission ID, objective and briefing pointers. Preview validates the target against current placements before changing only the latter two live pointers between frames. It leaves event logic, title artwork, map, pilot and unlock state alone. Exit or reload the original state to discard it.
- No network debugger port is used. The harness exposes memory, state serialization, fixed-frame input and framebuffer capture. It does not implement CPU tracing, breakpoints, an all-thread halt, hot code replacement or arbitrary FES execution. Use a fresh boot for executable changes.
- The font path uses existing English glyph assets. Module-relative `45E6C` maps ASCII through the table at BOOT `E48B0`. Lookup at `45A94` uses the table at `E49E8`. Drawing at `46320` shares advance routine `46064` with measurement. Changes within `46090–460E8` select a 96-byte table at BOOT `CF2DC` in this build. The allocator reports its actual position. Existing HI16 and LO16 relocations are kept. Non-ASCII takes the old path.
- Spacing uses rounded sixteenths of nominal size and the normal one-pixel adjustment. The original height and line spacing remain in place. Use explicit newlines. `qa.py` estimates widths after expanding names, ranks, units and numeric placeholders. Actual menus can vary by game state.

| Surface | Nominal size | Estimated width limit in pixels |
|---|---:|---:|
| Prologue | 12 | 316 |
| Mission objective | 14 | 224 |
| Briefing | 14 | 232 |
| Pilot creation | 14 | 230 |
| Main menu | 14 | 300 |
| Mission menu and pause | 14 | 268 |
| Versus and results | 14 | 280 |

The mission panel checker tests for distinct visible text masks, blank captures and edge contact. It cannot judge translation meaning or detect every internal overlap. Inspect the recorded PNG when a report is ambiguous. For a defect, record build hash, state or fresh inputs, visible screen, record or PIDX ID, expected text and screenshot path.

## Isolated interactive playtest

Use a fresh directory for each run. Copy the installed core and assets from the project's local emulator directory. The frontend discards audio.

```powershell
$id = 'GBT-' + (Get-Date -Format 'yyyyMMdd-HHmmss')
$run = "work/playtests/$id"
New-Item -ItemType Directory -Path "$run/emulator/save"
Copy-Item -Recurse -LiteralPath work/emulator/PPSSPP -Destination "$run/emulator/PPSSPP"
py -3.11 -u tools/headless.py --patched --playtest $id --run
```

In a second PowerShell terminal at the project root, set `$run` to the same directory. Send one batch when `ready` exists. It contains the next input number.

```powershell
function Send-PlaytestInput([string]$Actions) {
    if (!(Test-Path -LiteralPath "$run/ready")) { throw 'Host is busy or closed' }
    Remove-Item -LiteralPath "$run/ready"
    Set-Content -LiteralPath "$run/queue" -Value $Actions -Encoding ascii
    Rename-Item -LiteralPath "$run/queue" -NewName input
}
Send-PlaytestInput '100 245 380 start 145 start 90'
```

Inspect `raw/NNNN.png` alongside `route.tsv`. An integer advances neutral frames. A bare button holds six frames then releases for forty. For example, `up+cross/95/2` boosts forward for 95 frames and releases for two. Use `save:hub` once per build and `load:hub` on the identical build only. Loading advances two neutral frames. Memory Stick writes persist independently. Interactive mode excludes RAM dumps and preview commands. Send `quit` when ready to close. For a changed build, check the ISO hash and cold boot before loading a pilot from the isolated stick.
