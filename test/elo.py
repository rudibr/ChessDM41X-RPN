import os
import sys, random, math, chess
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tools')); sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tools')); sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','test'))
import ref, hp41, bench
from decimal import Decimal as D
from harness import sq_to_q, q_to_sq   # FOCAL layout (B=40)

def mc_move(b, depth):
    bm, v, lg, ic, n = ref.Pos(b).search(depth)
    f, t = ref.sq_of(bm[0]), ref.sq_of(bm[1])
    return f, t

_FOCAL = [None]
def focal_move(b, depth):
    if _FOCAL[0] is None:
        _FOCAL[0] = bench.boot(os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','src'),'chess.src'))
    m = _FOCAL[0]
    bench.load(m, b.fen())
    m.R[8] = D(sq_to_q(b.ep_square)) if b.ep_square is not None and b.has_legal_en_passant() else D(0)
    m.R[29] = D(depth); m.R[15] = D(-10**9); m.R[16] = D(10**9)
    m.steps = 0
    m.run('60')
    return q_to_sq(int(m.R[31])), q_to_sq(int(m.R[32]))

def rnd_move(b, depth, r=random.Random(9)):
    m = r.choice(list(b.legal_moves)); return m.from_square, m.to_square

PLAYERS = {'MC1': (mc_move, 1), 'MC2': (mc_move, 2), 'MC3': (mc_move, 3), 'MC4': (mc_move, 4),
           'F1': (focal_move, 1), 'F2': (focal_move, 2), 'F3': (focal_move, 3), 'RND': (rnd_move, 0)}

def openings(n, seed=1):
    r = random.Random(seed); out = []
    while len(out) < n:
        b = chess.Board()
        for _ in range(4): b.push(r.choice(list(b.legal_moves)))
        if b.fen() not in out: out.append(b.fen())
    return out

def play(white, black, fen, maxply=200):
    b = chess.Board(fen)
    while True:
        if b.is_checkmate(): return 0 if b.turn else 1
        if b.is_stalemate() or b.is_insufficient_material() or b.can_claim_draw() or b.ply() >= maxply:
            return 0.5
        fn, d = PLAYERS[white if b.turn else black]
        f, t = fn(b, d)
        mv = chess.Move(f, t)
        if b.piece_type_at(f) == chess.PAWN and chess.square_rank(t) in (0, 7):
            mv = chess.Move(f, t, chess.QUEEN)
        assert mv in b.legal_moves, (white, black, b.fen(), mv)
        b.push(mv)

if __name__ == '__main__':
    a, c, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
    k = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    s = 0; g = 0
    for fen in openings(n)[k:k+1] if len(sys.argv) > 4 else openings(n):
        s += play(a, c, fen); s += 1 - play(c, a, fen); g += 2
    p = s / g
    e = 400 * math.log10(p / (1 - p)) if 0 < p < 1 else float('inf') * (1 if p == 1 else -1)
    print('%s vs %s: %.1f/%d  score %.3f  Elo diff %+.0f' % (a, c, s, g, p, e), flush=True)
