# Third-party components

## Included in this repository

- [chess.js](https://github.com/jhlywa/chess.js) provides the rules used by the panel. The [BSD 2-Clause notice](licenses/chess.js.txt) covers the vendored [chess.js file](vendor/chess.js).
- The [Cburnett chess pieces](https://github.com/lichess-org/lila/tree/master/public/piece/cburnett) by Colin M.L. Burnett are included under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The source SVGs are in [tests/fixtures/tas](tests/fixtures/tas). The raster sprites in [src/python/benchpieces](src/python/benchpieces), rendered board fixtures and board artwork in the documentation and demo use the same license. Changes include rasterization, sizing, board layout, color and check highlights.

## Local dependencies

- Stockfish runs as an external UCI process. No engine binary or network files are bundled. See [Stockfish](https://github.com/official-stockfish/Stockfish) for its GPL terms and source.
- The Python environment installs chess, MLX, mlx-metal, NumPy and Pillow from [requirements.txt](src/python/requirements.txt). Package licenses are provided with their respective distributions. The chess package is [python-chess](https://github.com/niklasf/python-chess).
- The optional Syzygy installer retrieves endgame tables and checksums from the [Lichess mirror](https://tablebase.lichess.ovh/tables/standard/). The tables are excluded from source control.
- [ChessQueries](https://github.com/JSeytre/chessqueries) Lite v4 model weights are supplied separately by the user. The local En Croissant package identifies the model license as [PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/). Review the accompanying model notices before use. The model includes a fine-tuned DINOv2 encoder from Meta Platforms, Inc. and affiliates, under [Apache 2.0](https://github.com/facebookresearch/dinov2/blob/main/LICENSE).

> Required Notice: Copyright (c) 2026 Joël Seytre.

The above notices apply to their respective components. No general redistribution license has been selected for the original project code.
