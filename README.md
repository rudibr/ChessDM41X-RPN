# ChessDM41X-RPN

A chess program for the SwissMicros **DM41X** (and other HP-41CX-compatible systems), written in **HP-41 RPN (FOCAL)** and packaged as a ROM module (`.mod`). Because it runs from ROM, it does not use any program memory.

![Example game](docs/example-game.gif)

*Example game: RPN level 3 (White) vs RPN level 2 (Black): the first 35 moves. The panel shows each move as it would be keyed on the DM41X.*

## Install

1. Copy `rom/CHESS.MOD` to the DM41X (USB disk, `MOD` folder).
2. Load it into a free port. It uses XROM 13.
3. Set `SIZE` to at least 254.

## Play

`XEQ "CHESS"`

1. `SIDE 1=W 2=B`: key 1 to play White or 2 to play Black, then `R/S`.
2. `LEVEL 1-3`: key the level, then `R/S`.
3. `YOUR MOVE`: key your move as four digits, *from* square then *to* square, file then rank. For example, `5254` is e2–e4 and `7163` is g1–f3. Then `R/S`.
4. The program shows `THINKING`, then its reply in the same format, e.g. `ME 5755` (e7–e5).

Castling is entered as the king's move (`5171` = O-O). En passant is supported. Promotion is always to a queen. An illegal move shows `ILLEGAL`. Mate, stalemate and draws are announced.

| Level | Time per move (DM41X, FAST) |
|---|---|
| 1 | ~11 s |
| 2 | ~80 s |
| 3 | ~12 min |

## Strength and timings

### Matches played

There were 372 games between the two programs, plus 90 against Stockfish (see below). Each pairing played both colours from the same short random openings (4 random plies). The M-code games used `test/ref.py` (in ChessDM41X-Nut-mcode), which plays exactly the same moves as the ROM. The RPN games ran in the FOCAL simulator (`tools/hp41.py`). On a real DM41X the moves are identical; only the time per move differs.

| Player 1 | Player 2 | Games | Points (P1) | Score | Elo diff |
|---|---|---|---|---|---|
| M-code L1 | Random mover | 60 | 30.5 | 50.8 % | (n/a¹) |
| M-code L2 | M-code L1 | 60 | 51.0 | 85.0 % | +301 |
| RPN L1 | M-code L1 | 60 | 29.0 | 48.3 % | −12 |
| RPN L2 | M-code L2 | 50 | 32.0 | 64.0 % | +100 |
| RPN L2 | RPN L1 | 50 | 44.0 | 88.0 % | +346 |
| M-code L3 | M-code L2 | 40 | 35.5 | 88.8 % | +359 |
| M-code L4 | M-code L3 | 20 | 14.5 | 72.5 % | +168 |
| RPN L3 | M-code L3 | 16 | 9.0 | 56.3 % | +44 |
| RPN L3 | RPN L2 | 16 | 15.5 | 96.9 % | +597² |
| **Total** | | **372** | | | |

¹ Level 1 wins nearly all the material against a random mover but often cannot force mate, so most of those games end as draws by repetition.
² The sample is small, so this difference is overstated.

### Rating ladder

| Level | M-code relative Elo | RPN relative Elo | M-code Elo | RPN Elo | M-code time/move | RPN time/move |
|---|---|---|---|---|---|---|
| 1 | 0 | ≈ −10 | ~320 ± 110 | ~320 ± 110 | 0.3 s | 11 s |
| 2 | +300 | ≈ +370 | ~610 ± 100 | ~680 ± 100 | 1.5 s | 80 s |
| 3 | +660 | ≈ +720 | ~1010 ± 70 | ~1070 ± 75 | 9 s (max ~44 s) | ~12 min |
| 4 | +830 | – | ~1210 ± 70 | – | 95 s (max ~265 s) | – |

- *Relative Elo* is measured from the matches above, with M-code level 1 set to 0.
- *Elo* is a combined fit of all 462 games, anchored to Stockfish at `UCI_Elo` 1320 (see below). ± is one standard error.
- *Times* are averages measured on the DM41X in FAST mode. Real-HP-41 times are about 50× longer.
- At the same level the RPN version plays slightly better. Given equal thinking time, though, the M-code version is far stronger: level 4 thinks about as long as RPN level 2 and is about 500 Elo better.

### Stockfish calibration

Stockfish 16 played with `UCI_LimitStrength` on and `UCI_Elo` set to 1320, its lowest setting, at 0.1 s per move. Each match used 10 random openings, with each opening played once with each colour.

| DM41X program | Games | W / D / L | Score | Performance |
|---|---|---|---|---|
| M-code L4 | 20 | 6 / 3 / 11 | 37.5 % | ~1230 |
| M-code L3 | 20 | 2 / 2 / 16 | 15.0 % | ~1020 |
| RPN L3 | 20 | 0 / 6 / 14 | 15.0 % | ~1020 |
| M-code L2 | 20 | 0 / 1 / 19 | 2.5 % | ~680 (very uncertain) |
| M-code L1 | 10 | 0 / 0 / 10 | 0 % | – |

The final figures in the ladder come from a single maximum-likelihood fit of all 462 games. Some caveats:

- Stockfish's `UCI_Elo` is calibrated against other engines (CCRL-style ratings), not against human FIDE ratings.
- 1320 is the lowest setting, so levels 1–2 are mostly placed by the self-play results and are much less certain.
- Stockfish played at a much faster time per move than it was calibrated at.

In short: level 4 is roughly comparable to a 1200-rated engine, and levels 1–2 are beginner strength.

## Repository layout

| Path | Contents |
|---|---|
| `rom/CHESS.MOD` | Ready-to-use ROM image |
| `rom/CHESS_listing.txt` | Full program listing |
| `src/chess.src` | FOCAL source (with a small `#def`/`{expr}` preprocessor) |
| `tools/hp41.py` | FOCAL parser, simulator and byte encoder |
| `tools/rombuild.py` | ROM page and `.mod` builder (compiled jumps, FAT, checksum) |
| `tools/buildchess.py` | Build script |
| `test/` | Simulator-based tests and match scripts (need `python-chess`) |

## Rebuild

```
cd tools
python3 buildchess.py ../src/chess.src     # writes CHESS.MOD and chess.rom
```

The output is byte-identical to `rom/CHESS.MOD`.

## Internals

- The board is held in registers R40–R140 on a width-9 layout.
- The search is negamax alpha-beta, with captures ordered first at interior nodes.
- The evaluation is material plus a centrality table at R183–R253.

## Acknowledgements

- [python-chess](https://github.com/niklasf/python-chess) (GPL-3.0) refereed the test games. It checked that every move was legal and detected mate, stalemate and draws. It is a test dependency only and is not part of the ROM.
- [Stockfish](https://stockfishchess.org) 16 (GPL-3.0), at reduced strength, was the rated opponent used to anchor the Elo figures. It was used for testing only and is not part of the ROM.
