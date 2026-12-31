# Translation and test coverage • 0.8.0

## Scope

One supplied Japanese PSP ISO, ULJS-00025 v1.02, firmware field 1.52. English is the project target. [Build instructions and hashes](../README.md) identify the input. The input hash is a local fingerprint. No external dump certification, other editions or DLC are covered.

The extractor indexed 53 disc files and 6,674 PIDX assets. It also mapped 4,662 references to 4,486 distinct paths in 124 FSTS file sets. The original extents round-tripped byte for byte. Local manifests in `work/source/` include `disc.json`, `inventory.json`, `records.json`, `events.json`, `placements.json`, `graphics.json` and `layout.json`.

## English content

| Executable records | Count |
|---|---:|
| Mission titles, objectives and briefings | 187 |
| Units / weapons / pilots | 77 / 46 / 32 |
| Locations / ranks / factions | 27 / 9 / 2 |
| Prologues / pilot creation | 15 / 9 |
| Main menus / mission menus / pause / results | 17 / 13 / 7 / 4 |
| Versus / network / storage | 31 / 10 / 25 |
| Debug and test strings | 58 |
| **Total** | **569** |

All 569 IDs have English text, source hashes and verified placements. 552 records use CP932 and 17 use UTF-8. There are 496 records with relocatable references and 73 fixed records. The executable includes 617 checked data references. Distinct IDs stay separate even when their English bytes share storage.

- **Missions.** 31 `me_`, 31 `mz_`, 16 `mt_` and 8 `mv_` table entries supply 258 title, objective and briefing fields. Reuse accounts for the smaller record count. The two main campaign introductions retain the pilot name substitution and the original text timing.
- **Event text.** All 86 FES 1.11 pools were scanned from the little-endian offset at byte 18. One non-ASCII text field was found, the 28-byte warning at `me_70:3C60` in asset 3140. The patched pools are all ASCII. Most event references are resource IDs and voice cues. No separate general dialogue transcript was found.
- **Graphics.** 284 of 2,603 GIMs were localized, including 86 loading titles, 72 mission selection titles, 123 other interface graphics and three developer slides. These include control help, keyboard tabs, ranks, pilot labels, map and stat labels, gallery entries and battle warnings. See the [graphic index](../work/ui/graphics.json). Source GIMs were decoded and checked for lossless visible index round trips. This codec test cannot detect unrecognized text in art. All 215 affected compressed copies were decoded and compared with the edited assets.
- **Movies.** Both epilogues, character names, job titles and production labels were typeset in English. Each ending decodes to 2,165 frames. Both retain the PSMF size, packet layout, timing and audio. The opening was sampled and kept intact. The PSP title in PARAM.SFO is English.
- **Voice and music.** 1,452 AT3 clips and associated VAD files in the archive and 25 disc AT3 tracks are unchanged. Spoken Japanese has no new subtitles or dub. The game does not supply a text line for each voice clip.

## Review record

The source and English are keyed by the same offset IDs. The review covered the 569 extracted records, one event line, image labels and both ending text sets. The English files identify every inserted ID. The following notes describe substantive editorial decisions. There is no independent second-reviewer sign-off.

1. **Accuracy.** Compared objectives with adjacent briefings. In `0C3580` the player sets the ambush. In `0C4F28` the player must guard the mine and stop the inbound transport. The bulkhead warning reports an attack in progress. The two epilogues retain the factions' different views of the war. The prototype slide in asset 6376 ends with an unfinished thought, matching the source.
2. **Editorial.** Used direct orders in the mission panels and third-person narration for the prologues. Kept the timed fragments at `0D1260–0D1474` and the separate quoted name at `0D1370`. The pilot's gender is selectable. The narration avoids assuming it. The short radio call in 6382 addresses the player. Personal names follow the [207-entry glossary](../work/glossary/terms.json). Agar is the project choice where English sources differ. Unknown profile information is left open.
3. **Proofreading and fit.** Rechecked spellings, substitutions and line breaks. Revised `0C49A8`, `0C4A2C` and `0C5094` after width warnings. Verified all 172 briefing and objective panels with the renderer. `0CF0A0` keeps the pilot, old rank and new rank in order. Build checks enforce the order of format specifiers and the Cross prompt marker. Line breaks are placed by hand.

## Test evidence

See [campaign and versus testing](#campaign-and-versus-playtest) for the 0.1.1–0.1.3 results. The following baseline checks were made during 0.1.0–0.1.1 development. The [screenshot index](../work/ui/screens.json) distinguishes ordinary play from previews. Tests used the local headless PPSSPP software renderer with audio discarded and WLAN off.

- Fresh Federation creation through name entry, confirmation, prologue, mission selection, sortie and combat. Zeon pilot creation, save, later cold boot, ordinary load, sortie and battle pause. The saved pilot was created during development of 0.1.0.
- For every mission row, the two text pointers were previewed separately in the same Zeon mission selection and sortie windows. All 63 distinct briefing texts and 57 distinct objective texts yielded distinct nonempty glyph masks within the panel borders. The title, map and units in these previews belong to the host mission. This checks fit only. See [panel records](../work/ui/20261229-193200/panels.json).
- Both translated ending streams played through the credits and returned to the title in opening-slot previews. A first encode had stalled there. Restoring H.264 HRD timing with a bounded video buffer fixed it. These tests bypassed the campaign unlock conditions.
- QA checks 283 records against group-specific width estimates. Other records use storage, character and pointer checks, with visual spot checks. The residual scan covers known source strings of at least four bytes in the mapped executable range, excluding keyboard and font tables.

## Campaign and versus playtest

The isolated PPSSPP run cleared Enemy Advance on 0.1.1 and both Jungle Encounter and The Front Line on 0.1.3. The final build loaded all three pilot slots after shutdown. Retested the pilot creation labels, Corporal rank and Port terrain name after cold boots. Also checked the two Zeon unlock briefings, both faction records, available gallery models and solo Survivor results. The original disc showed the same Survivor time discrepancy under identical inputs. The 414 captured screens and test saves stay local.

## Remaining scope and compatibility

The first public build uses the same ISO bytes as the 0.1.3 playtest. Neither campaign has been completed. Remaining gaps include later unlocks, the bulkhead warning, all rank variants, every possible player name, the developer slideshow, full versus coverage and ad hoc multiplayer. Hardware testing needs a compatible PSP. Multiplayer testing needs another compatible peer.

The original logo's Japanese subtitle, save thumbnail, copyright marks, keyboard kana and individual human staff and performer names in the credits are retained. Some original English labels and loading subtitles use the game's spelling. Review of the other 2,319 GIMs was selective. The ten TM2 model textures, embedded model art and opening frames have no exhaustive visual certification. Sound-authoring spreadsheets and lists, update files, fonts, glyph conversion tables, script opcodes and resource paths are preserved. The script scan does not prove that unrecognized fields or images contain no further language.

The executable uses the supplied readable BOOT ELF inside the original EBOOT extent. It is unsigned. A stock retail PSP may reject it. No original file was enlarged, no new memory region was allocated and the original BOOT, disc layout and save ID remain intact. Packed C strings can begin at unaligned addresses. A hardware test should check direct reads, the MIPS spacing change, compressed loads and both re-encoded H.264 streams on the PSP media engine. PPSSPP success alone cannot establish compatibility.
