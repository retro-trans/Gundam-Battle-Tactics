# Changelog

## 0.8.0 • 2026-12-31

First English release for the Japanese PSP disc ULJS-00025 v1.02.

- Includes the campaign text, menu and graphic translations, both ending sequences and all fixes through 0.1.3. The English ISO is byte-identical to that local test build.
- Added the full xdelta patch for an original ISO, Retro Trans Automatic support, a build manifest, validation results and checksums. No previous public build or DLC requires an upgrade patch.

## Repository setup • 2026-12-30

- Added contributor instructions, build steps, verification notes and project credits. Kept game data, private drafts, test saves and builds out of Git.
- Omitted absolute paths from newly generated xdelta headers. Verified that a clean build and patch round trip reproduce the same 0.1.3 ISO. The game content is unchanged.

## 0.1.3 • 2026-12-29

- Corrected the military port map name in sortie, pause and shared map selection graphics. Matched the existing Port field label. Added the glossary entry.
- Rechecked all three UI fixes on 0.1.3. Cleared Jungle Encounter and The Front Line, loaded the earlier Enemy Advance save and verified all three pilot slots after shutdown. Compared Survivor results against the Japanese disc.
- Verified the local patch against the original ISO. See the [campaign and versus test results](docs/coverage.md#campaign-and-versus-playtest).

## 0.1.2 • 2026-12-29

- Changed the pilot creation option and heading to Gender and Select Gender. Replaced doubled labels on all nine rank cards with one centered rank.
- Adjusted the width check to simulate ten letters, the observed name-entry limit. Added an isolated interactive mode to the muted headless test tools with checkpoints, combined controls and numbered captures.
- Verified the patch locally and loaded a 0.1.1 pilot after a cold boot.

## 0.1.1 • 2026-12-29

- Translated the development slideshow's opening fragment, directional controls and NT-1 radio call. Only GIMs 6376, 6379 and 6382 differ from 0.1.0. The total is now 282 localized GIMs.
- Extended the inspection tools to read palettes before pixel data and 16-bit 5551 palettes. Verified visible index round trips on all 2,603 GIMs.
- Verified the new patch against the clean source and retained the previous test build as a delta. Local testing only.

## 0.1.0 • 2026-12-29

First local English test build for the Japanese PSP disc ULJS-00025, revision 1.02.

- Translated 569 executable records, covering both campaign introductions, mission text, pilot creation, unit and weapon names, menus, storage, multiplayer prompts and debug labels. Updated the PSP title field while keeping the save identifier.
- Added proportional ASCII spacing to the game's text renderer. Repacked relocatable strings into the original executable's data area.
- Localized 279 indexed graphics and the bulkhead warning in `me_70`. Updated all 213 affected compressed copies.
- Localized the epilogues and selected credits in both ending movies. Fixed a stall after the credits during testing. Preserved original audio and movie packet timing.
- Added a glossary, extraction and rebuild tools, a muted headless PPSSPP test harness, mission previews and validation. Corrected the fit of objectives in `mz_61`, `mz_22` and `mz_41`.
- Verified the xdelta round trip and started battles on both sides. See [coverage](docs/coverage.md) for test limits and retained Japanese material.

No public release.
