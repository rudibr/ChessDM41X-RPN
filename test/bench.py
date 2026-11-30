import sys; sys.path.insert(0,'.')
import hp41, chess, random
from decimal import Decimal as D
from harness import sq_to_q, IO
def positions(n=8, seed=7):
    rnd=random.Random(seed); out=[]
    while len(out)<n:
        b=chess.Board()
        for i in range(rnd.randint(8,30)):
            if b.is_game_over(): break
            b.push(rnd.choice(list(b.legal_moves)))
        if not b.is_game_over() and not b.is_check(): out.append(b.fen())
    return out
VAL={1:100,2:300,3:310,4:500,5:900,6:0}
def load(m, fen):
    b=chess.Board(fen)
    for sq in chess.SQUARES:
        m.R[sq_to_q(sq)]=D(0)
    sc=0
    for sq,pc in b.piece_map().items():
        v=pc.piece_type*(1 if pc.color else -1)
        q=sq_to_q(sq)
        if pc.piece_type==6 and sq==(4 if pc.color else 60) and b.has_castling_rights(pc.color): v=v*D('6.1')/6
        if pc.piece_type==4:
            if (pc.color and ((sq==0 and b.has_queenside_castling_rights(True)) or (sq==7 and b.has_kingside_castling_rights(True)))) or \
               (not pc.color and ((sq==56 and b.has_queenside_castling_rights(False)) or (sq==63 and b.has_kingside_castling_rights(False)))):
                v=v*D('4.1')/4
        m.R[q]=D(v)
        sc+=VAL[pc.piece_type]*(1 if pc.color else -1)
        if pc.piece_type==6: m.R[5 if False else (6 if pc.color else 7)]=D(q)
    m.R[4]=D(1 if b.turn else -1); m.R[5]=D(sc); m.R[8]=D(0)
def boot(src):
    prog=hp41.parse(src)
    io=IO(lambda a: 1 if 'SIDE' in a else (1 if 'LEVEL' in a else None))
    m=hp41.HP41(prog,size=400,io=io)
    try: m.run('CHESS')
    except hp41.Stop: pass
    return m
def search(m, depth):
    m.R[29]=D(depth); m.R[15]=D(-10**9); m.R[16]=D(10**9)
    s0=m.steps; m.run('60'); return m.steps-s0, int(m.R[31]), int(m.R[32]), m.R[14]
if __name__=='__main__':
    src=sys.argv[1]; depth=int(sys.argv[2])
    tot=0
    for fen in positions():
        m=boot(src); load(m,fen); st,f,t,best=search(m,depth); tot+=st
        print(st, f, t, best)
    print('TOTAL', tot)
