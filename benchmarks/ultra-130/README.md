# Ultra benchmark · 130 games

[Replay the PGN](matches.pgn) · [Download the per-game CSV](results.csv) · [Check the archive](../../tools/check_archive.py)

This run used the original Turkish build, Satranç Lab, on 24 December 2026. The PGN retains that name. The run was stopped after 65 complete opening pairs out of a planned 350. Each opening was played with both colors.

| Opposing Stockfish 19 setting | Games | Wins | Draws | Losses | Score |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2000 | 22 | 22 | 0 | 0 | 100.0% |
| 2400 | 22 | 22 | 0 | 0 | 100.0% |
| 2800 | 22 | 22 | 0 | 0 | 100.0% |
| 3000 | 22 | 21 | 1 | 0 | 97.7% |
| 3190 | 22 | 17 | 5 | 0 | 88.6% |
| Unrestricted | 20 | 0 | 18 | 2 | 45.0% |
| **Total** | **130** | **104** | **24** | **2** | **89.2%** |

The panel used unrestricted Stockfish 19. The other process used the listed UCI_Elo setting or ran unrestricted. Both processes used 10 threads, 1 GiB hash each, no pondering and three- to five-piece Syzygy tables. Ultra allowed 80, 100 or 160 ms per move according to the position. Forced moves skipped search. The test measured engine play without display capture, mouse timing or a game clock.

The score counts each draw as half a point. Across the five limited settings the engine earned 107 of 110 points. The local model matched the observed score against the logistic expected score for the 55 rated pairs. It yielded **3588**, beyond the highest calibrated setting of 3190. The nominal 95% Hoeffding interval has a lower bound of 3130 and no finite upper bound under the independent-pair assumption. The assumptions omit early stopping, shared openings and uncertainty in engine calibration. Treat this as an extrapolation. It cannot establish a human rating or a platform rank.

The CSV uses level 0 for unrestricted play. White means the panel played White. The plies column counts half-moves after the opening. With the installed Python runtime, run the following from the repository root to replay all 14,029 half-moves and compare pairings, game headers and scores.

```sh
"$HOME/Library/Application Support/ChessLabVision/runtime/bin/python" tools/check_archive.py
```

To collect another sample, select **Elo testi**, **Motor karşılaşması**, **Ultra**, **Tüm seviyeler** and **Tam seri**. This starts the 700-game schedule. A new run can differ because search timing and multithreaded engine decisions vary.
