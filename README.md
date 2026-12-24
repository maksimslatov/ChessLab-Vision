<div align="center">
  <img src="assets/mark.png" width="108" alt="ChessLab Vision knight">
  <h1>ChessLab Vision</h1>
  <p>Read a chessboard on your Mac, check a move and compare engines offline.</p>
  <p><strong>Apple silicon</strong> · Swift and AppKit · MLX · UCI · English and Turkish</p>
  <p><a href="docs/TR.md">Türkçe kullanım kılavuzu</a> · <a href="docs/walkthrough.mp4">16-second demo</a> · <a href="benchmarks/ultra-130/README.md">130-game report</a> · <a href="src/README.md">Code guide</a></p>
</div>

![A sample board and the analysis panel showing Qxf7 mate](docs/analysis.png)

In this example the queen on h5 can capture f7 because the bishop on c4 protects it. ChessQ Lite reads the example position, chess.js checks the legal moves and Stockfish finds mate. The arrow and captions are demo annotations. The app itself is the floating panel on the right.

## Install on macOS

Use an Apple silicon Mac, Xcode Command Line Tools and [Homebrew](https://brew.sh/). The Swift deployment target is macOS 15.2. The full installation was tested on macOS 27.2.1 with Python 3.11. The pinned MLX packages also need compatible wheels for your macOS version.

From the cloned repository, run one command.

```sh
bash install.sh
```

The installer uses Homebrew for any missing Python 3.11, OpenSSL or Stockfish dependencies. It creates an isolated Python environment, builds a locally signed app and installs it in your Applications directory. No administrator access is needed for the app copy. To update, pause running benchmarks, close the app, pull the changes and run the same command.

```sh
open "$HOME/Applications/ChessLab Vision.app"
```

**For board recognition**, provide ChessQ Lite v4 separately. The app looks for `chessq-lite-v4.safetensors` in `~/Library/Application Support/ChessLabVision/` or in the vision resources of an existing [En Croissant](https://encroissant.org/) installation at `/Applications/en-croissant.app`. The model has noncommercial terms. See [third-party notices](THIRD_PARTY.md). Engine benchmarks work without the model.

The built-in engine option looks for an executable named `stockfish` in the support directory, then the En Croissant ARM Mac engine and finally `/opt/homebrew/bin/stockfish`. For optional three- to five-piece Syzygy tables, run `"$HOME/Library/Application Support/ChessLabVision/runtime/bin/python" scripts/installtables.py`. This downloads tables from the Lichess mirror and verifies their checksums.

## Choose a language

Use **TR / EN** in the top right of either window. The panel and benchmark window change together and remember your choice. On first launch, a Mac with Turkish as the preferred language starts in Turkish. Other Macs start in English. You can switch while analyzing a position.

## Analyze a position

1. Open a board in your own chess app or an offline analysis window. Choose **Select board** and select the 64 squares without the clock or borders. If macOS shows a sharing picker, choose the display containing the board.
2. Confirm the side to move under **Side to move**. A single image cannot establish castling history, en passant rights or the last move. Starting from the initial position lets the panel track moves.
3. Choose a search profile. Ultra uses 80–160 ms per search. Maximum uses 5–15 seconds. The clock reader and tactical scoring are optional. **All moves** shows legal alternatives with a tactical score from 0 to 100.
4. Use **Connect engine** to select a trusted UCI executable or a standalone engine that reads the display and prints a coordinate move. Imported programs run with your user permissions.

The panel starts in suggestion mode. Optional mouse control requires macOS Accessibility access. Choose the playing color and board orientation separately. Press **Esc** to stop automatic play. Promotions require manual input. Use automation only on boards you control or where the rules explicitly allow engine assistance.

## Test engine performance

Open **Elo test** for matched openings with colors reversed. The engine test runs two local Stockfish processes. The image simulation adds recognition of rendered positions and simulated input timing. Neither benchmark moves the system pointer. A full run can keep the CPU busy for hours. **Pause** pauses it and **Resume** resumes it. Closing the panel alone leaves the tournament running.

The [archived Ultra run](benchmarks/ultra-130/README.md) ended after **130 games** with 104 wins, 24 draws and 2 losses. The results describe that engine configuration against selected opponents. An extrapolated local estimate has no direct conversion to a FIDE or online rating.

![Paused Ultra run and the breakdown by opponent](docs/benchmark.png)

## Local files and privacy

The built-in recognition path processes cropped frames in memory. The macOS sharing picker may provide a full display stream before cropping. The demo uses a generated board and recorded results. It contains no personal desktop recording. Third-party engines are separate programs with their own behavior.

The app stores its Python runtime, local signing identity, optional tables and tournament data under `~/Library/Application Support/ChessLabVision/`. Keep the Signing directory private. **Open folder** opens the selected tournament's PGN, CSV and Markdown reports in Finder. New runs export both `Report.md` and `Rapor.md`.

## Find your way around

Start with the [code guide](src/README.md) to follow a board image through the app or trace a benchmark result.

| If you want to… | Start here |
| --- | --- |
| Change screen selection, macOS permissions or UCI | [src/macos](src/macos) |
| Edit the panel, charts or English text | [src/ui](src/ui) |
| Work on recognition, matches or scoring | [src/python](src/python) |
| Reproduce a bug or run a fixture | [tests](tests) |
| Check archived games or install tables | [scripts](scripts) |
| Explore the saved Ultra results | [benchmarks](benchmarks/ultra-130) |
| Find the icon, demo or dependency notices | [assets](assets) · [docs](docs) · [THIRD_PARTY.md](THIRD_PARTY.md) |

## Development

Install Node.js for the JavaScript tests. Run the following after installation.

```sh
bash build.sh
bash test.sh
bash test.sh --vision
```

The basic suite exercises the panel, move scheduling, clock parsing, target validation and the archived game replay. The vision suite also requires the model, Stockfish and a graphical macOS session. Its native tests use fixture frames and a recording sink in place of mouse events.

The [dependency notices](THIRD_PARTY.md) cover external components. The original source has no public license grant.

The synthetic check fixtures are included. To regenerate them with the optional Playwright dependency, install Playwright and its Chromium browser, then run `node tests/fixtures/checks.cjs`.
