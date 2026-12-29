# Editing the English translation

## Set up a checkout

Use 64-bit Windows, Python 3.11 x64, PowerShell 7 (`pwsh`), Arial and FFmpeg with libx264 and libass on PATH. The test environment used FFmpeg 9.0.2. Run Python with assertions enabled. The ISO builder checks the [source fingerprint](../README.md#apply) before extraction. Leave exactly one uncompressed original Japanese ISO in the repository root.

```powershell
$env:PYTHONUTF8 = '1'
New-Item -ItemType Directory -Force -Path work/source, work/output, work/bin
py -3.11 -m pip install -r tools/requirements.txt
py -3.11 tools/gbt.py extract
py -3.11 tools/gbt.py extract --write
py -3.11 tools/gbt.py find me_10
```

Extraction keeps the original archive, executable and Japanese strings in the ignored `work/source/` directory. Your English files survive extraction. The search command shows each matching ID and its role in the mission.

## Edit a line

Start with the ambush briefing at `0C3580`. Compare its source in local `work/source/records.json` with the `en` value in [strings.en.json](../work/translation/en/strings.en.json). Check the adjacent objective and the [glossary](../work/glossary/terms.json). Keep IDs, source hashes, control markers and the order of format specifiers intact. Use explicit `\n` breaks where the panel needs a second line.

| File | Editing notes |
|---|---|
| [strings.en.json](../work/translation/en/strings.en.json) | Edit the English field. Some mission titles also supply text for the loading and selection graphics. |
| [labels.en.json](../work/translation/en/labels.en.json) | Keys are graphic IDs. Check the [available space](../work/ui/graphics.json) and inspect the result in game. |
| [events.en.json](../work/translation/en/events.en.json) | The warning in me_70 occupies exactly 28 ASCII bytes without a null terminator. |
| [endings.en.json](../work/translation/en/endings.en.json) | Keep the line order and blank lines. The movie encoder uses fixed cues. |

First check accuracy against mission conditions, speaker and faction. Then edit for clarity and voice. Finish by proofreading names, substitutions, punctuation and rendered line breaks. Use the [test guide](debug_tools.md) to recreate a screen.

## Build and check

If a private `work/translation/en/strings.json` draft exists, the exporter reads it first and overwrites the English file when run with `--write`. Keep edits in the active file. Run the exporter before committing. Only the English copies belong in version control.

```powershell
py -3.11 tools/strip_jp.py
py -3.11 tools/strip_jp.py --write
py -3.11 tools/gbt.py check
py -3.11 tools/gbt.py build --write
py -3.11 tools/gbt.py verify
py -3.11 tools/qa.py --write
```

The write build generates both English movies and replaces the output ISO of the same version. For a dry run of the build, first generate both movie caches with `py -3.11 tools/endings.py --write`, then run `py -3.11 tools/gbt.py build`. Encoding and font versions can affect the output. Verification compares the full image with the expected changes, including the executable references and unchanged non-video packet data. QA checks glyphs, text widths and packed resources. The local layout report goes to `work/source/layout.json`.

To produce a local patch, supply xdelta3 3.1.0 at `work/bin/xdelta3.exe`. Run `py -3.11 tools/gbt.py patch --write`. This replaces the same-version delta, omits local path metadata, reapplies the result and checks that it recreates the exact ISO.

Keep the disc, extracted material, Japanese scripts, emulator, saves, screenshots and output files local. Review the staged diff before committing. The UI indexes describe local captures by filename. The PNG files themselves are excluded.
