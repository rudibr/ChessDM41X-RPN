# ChessDM41X-RPN

A chess program for the SwissMicros **DM41X** (and other HP-41CX-compatible systems), written in **HP-41 RPN (FOCAL)** and packaged as a ROM module (`.mod`). Because it runs from ROM, it does not use any program memory.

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

## Strength

These figures come from 372 computer-vs-computer games against this program and the M-code version ([ChessDM41X-Nut-mcode](https://github.com/rudibr/ChessDM41X-Nut-mcode)). The relative figures were measured; the absolute Elo is a rough estimate (±200 or more) and was not calibrated against a rated opponent.

| Level | Relative Elo (M-code L1 = 0) | Estimated Elo |
|---|---|---|
| 1 | ≈ −10 | ~800 |
| 2 | ≈ +370 | ~1100 |
| 3 | ≈ +720 | ~1250 |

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
