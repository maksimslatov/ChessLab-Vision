# Code guide

[Installation](../README.md) · [Türkçe](../docs/TR.md) · [Tests](../tests) · [Sample results](../benchmarks/ultra-130)

## Follow a move

1. **Select the board.** [index.html](ui/index.html) contains the controls. [panel.js](ui/panel.js) sends a `pick` event through WebKit. [main.swift](macos/main.swift) routes the event to [Capture.swift](macos/Capture.swift).
2. **Read a frame.** Capture crops the selected area. [Sharing.swift](macos/Sharing.swift) handles the system display picker. [vision.py](python/vision.py) returns 64 squares and a confidence value. For a recognition regression, start with [testcheck.py](../tests/python/testcheck.py) and the [fixtures](../tests/fixtures).
3. **Verify the position.** In [panel.js](ui/panel.js), `interpret` compares successive frames against legal moves from [chess.js](../vendor/chess.js). It tracks whose turn it is and retains known history.
4. **Ask the engine.** The panel calculates a time budget and sends UCI commands to [main.swift](macos/main.swift). The panel checks the returned move before showing it. [Clock.swift](macos/Clock.swift) supplies optional clock readings.
5. **Play only when enabled.** [Autoplay.swift](macos/Autoplay.swift) verifies the target window, board and selected color before posting input. [testevents.py](../tests/macos/testevents.py) checks the event sequence with a recording sink.

## Follow a benchmark

[elo.js](ui/elo.js) sends configuration from [elo.html](ui/elo.html) to [EloCenter.swift](macos/EloCenter.swift). It starts [benchrun.py](python/benchrun.py) as a separate process. [screenbench.py](python/screenbench.py) renders the optional vision fixtures. [benchstats.py](python/benchstats.py) writes the summary, CSV and bilingual reports. The Swift window polls the saved results. Closing that window leaves a running match intact.

## Change a translation

- [Language.swift](macos/Language.swift) stores the preference and synchronizes both windows. Native menus and dialogs use `localized`.
- Web labels use Turkish source text with English entries in [en.js](ui/en.js). [i18n.js](ui/i18n.js) translates text nodes, accessibility labels and tooltips. Use `msg` with numbered placeholders for changing values.
- [testlanguage.cjs](../tests/ui/testlanguage.cjs) checks a live recommendation. [testlanguage.py](../tests/macos/testlanguage.py) verifies the two windows and persistence across launches.

## Build and test

Run commands from the repository root. [build.sh](../build.sh) compiles the native source and copies UI files, the rules library and Python modules into the app bundle. Edit the sources here because the next build replaces the generated copy.

| Command | What it checks |
| --- | --- |
| `bash install.sh` | Local Python environment, signing and installation |
| `bash build.sh` | Compilation and bundle creation |
| `bash test.sh` | Panel logic, event scheduling, clock parsing, window checks and archived games |
| `bash test.sh --vision` | Also runs model, report, native language and simulated autoplay checks after a build |
