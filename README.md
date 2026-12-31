# Gundam Battle Tactics — translation project

An English fan translation of *Gundam Battle Tactics* for PlayStation Portable. The project supports the Japanese UMD **ULJS-00025, revision 1.02**. The English text covers the Federation and Zeon campaigns, menus, mission briefings, objectives and both endings. The voices remain in Japanese.

## Contribute

Help us proofread mission orders and test later missions on both sides. If an order is unclear, tell us what the briefing says and what the game actually asks you to do. For a display bug, please include the build number, faction, mission, emulator or PSP model, and a screenshot.

Join the [Retro Trans Discord](https://discord.gg/nZBZfTDfCP) to share feedback or help with testing.

## Play it

[Download the v0.8.0 English patch](https://github.com/retro-trans/Gundam-Battle-Tactics/releases/tag/v0.8.0) or [build it from the English files](#translate-it). You need a clean ISO from your own Japanese disc.

### Apply

In [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest), choose **Automatic**, refresh the catalog and select your original ISO. Choose **Latest** and save to a new ISO. For manual patching, use the asset below.

| Original disc image | Full patch | Tested output |
|---|---|---|
| Japan, ULJS-00025 v1.02, uncompressed ISO, 278,200,320 bytes | [`GBT-0.8.0.xdelta`](https://github.com/retro-trans/Gundam-Battle-Tactics/releases/download/v0.8.0/GBT-0.8.0.xdelta) | `GBT-0.8.0.iso` |

Use the original Japanese ISO as the source even if you have an earlier English build. Put the downloaded patch in `work/output/`, place xdelta3 in `work/bin/` and run the commands below from the repository root. The example writes a separate copy. Choose an unused output filename.

```powershell
$original = 'Gundam Battle Tactics (Japan) [PSP].iso'
Get-FileHash -Algorithm SHA256 -LiteralPath $original
.\work\bin\xdelta3.exe -d -s $original .\work\output\GBT-0.8.0.xdelta .\work\output\applied.iso
Get-FileHash -Algorithm SHA256 -LiteralPath .\work\output\applied.iso
```

| File | SHA-256 of the tested files |
|---|---|
| Japanese ISO | `db0831c2eedb3e9576aa5bc6ff5ea04210b95d6ad6f07a368a753611dde68071` |
| 0.8.0 full patch | `08b47f2ec9a670b781a344401ab0383df077a8d3f6569d51fd5fccb937f7c23a` |
| English ISO | `06039f79e2afa9bb1e5ac53f373aceb89e47c35bba33857ad10ff347ceb06cca` |

Players already using the local 0.1.3 build have the same English ISO. No upgrade is needed.

Back up your saves before playing. The patch keeps the original save ID. We loaded a 0.1.1 pilot in 0.1.3 and verified three test slots after restarting PPSSPP. A stock PSP may reject the unsigned executable.

In PPSSPP, open the English ISO. Circle confirms and Cross cancels. Choose **ABC** when naming a pilot to enter Latin letters.

## Check the translation

After [extracting your disc](docs/translation.md), look up a mission or a single record.

```powershell
py -3.11 tools/gbt.py find me_10
py -3.11 tools/gbt.py find 0C3580
```

The output shows the record ID, category, mission context, English text and reference locations. Match the ID to your local `work/source/records.json` to compare the Japanese. The [panel measurements](work/ui/20261229-193200/panels.json) show how the English briefings and objectives fit in the game.

## Translate it

Follow the [editing guide](docs/translation.md) to set up the tools. Put exactly one original ISO in the project root. Run the following from PowerShell after setup.

```powershell
py -3.11 tools/gbt.py extract --write
# Edit the en fields in work/translation/en/strings.en.json.
py -3.11 tools/strip_jp.py --write
py -3.11 tools/gbt.py check
py -3.11 tools/gbt.py build --write
py -3.11 tools/gbt.py verify
py -3.11 tools/qa.py --write
```

The build writes `work/output/GBT-0.8.0.iso`. Test your changes from a fresh boot so the game loads the new text.

## What is here

| Path | Purpose |
|---|---|
| [work/translation/en](work/translation/en/) | English strings, image labels, event text and ending captions |
| [work/glossary/terms.json](work/glossary/terms.json) | Names, ranks, terminology and references |
| [work/ui](work/ui/) | Graphic dimensions, screen coordinates and mission text measurements |
| [tools](tools/) | Extraction, editing, rebuilding, validation and emulator tools |
| [docs](docs/) | [Editing](docs/translation.md), [testing](docs/debug_tools.md) and [coverage](docs/coverage.md) |
| [CHANGELOG.md](CHANGELOG.md) | Changes by build |

## Using these tools

Building requires Windows x64, Python 3.11, [the Python packages](tools/requirements.txt), PowerShell 7, Arial and FFmpeg with libx264 and libass. To make and verify an xdelta after building, put xdelta3 at `work/bin/xdelta3.exe` and run the following.

```powershell
py -3.11 tools/gbt.py patch --write
```

The tool reapplies the patch and checks every byte against the build. For optional PPSSPP setup and test routes, see [debugging and reproduction](docs/debug_tools.md).

## Do not sell this

Please keep this fan translation free. Do not sell the patch or bundle it with a game image. Players supply their own copy of the Japanese game.

## Credits

| Role | Contributor |
|---|---|
| Project lead | pow |

OpenAI Codex assisted with translation, editing, tool development and emulator testing. The game supplies the in-game text glyphs. The build uses Arial for image labels and ending captions, FFmpeg for video, xdelta3 for patching and PPSSPP through libretro for testing. The [glossary](work/glossary/terms.json) lists the references used for names and terminology.

## Status

- **Translation** — All 569 identified executable records have English text. The build also changes 284 graphics, one event warning and both ending sequences. Some original artwork, keyboard characters and staff names remain in Japanese.
- **Review** — The text has had accuracy, editorial and proofreading passes. Independent human proofreading is still needed.
- **Playtesting** — Enemy Advance cleared on 0.1.1. Jungle Encounter and The Front Line cleared on 0.1.3. Both campaigns need further testing. Ad hoc multiplayer and physical PSP support remain unverified.

See [coverage and known limitations](docs/coverage.md) and the [changelog](CHANGELOG.md).
