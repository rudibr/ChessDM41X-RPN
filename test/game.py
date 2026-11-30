import sys; sys.path.insert(0,'.')
from harness import *
import time

def play(side, level, seed, maxply=60, verbose=False, illegal_tests=True):
    rnd=random.Random(seed)
    board=chess.Board()
    state={'expect_illegal':False,'last':None,'end':None,'steps':[], 'pending':None}
    comp_color = chess.BLACK if side==1 else chess.WHITE
    def apply_comp(code):
        fr,to=code_to_move(code)
        mv=chess.Move(fr,to)
        if board.piece_type_at(fr)==chess.PAWN and chess.square_rank(to) in (0,7):
            mv=chess.Move(fr,to,promotion=chess.QUEEN)
        assert board.turn==comp_color, 'not comp turn'
        assert mv in board.legal_moves, 'ILLEGAL COMPUTER MOVE %s in %s'%(mv,board.fen())
        board.push(mv)
    def script(a):
        if a in ('SIDE 1=W 2=B',): return side
        if a=='LEVEL 1-3': return level
        st=m.steps; state['steps'].append(st)
        if a.startswith('ME '):
            body=a[3:]
            code=body[:4]
            apply_comp(code)
            chk = body[4:5]=='+'
            assert chk==board.is_check(), ('check flag', a, board.fen())
            if 'MATE' in body:
                assert board.is_checkmate(), a; state['end']='usermated'; return None
            if 'DRAW' in body:
                assert board.is_stalemate(), a; state['end']='userstalemate'; return None
        elif a=='ILLEGAL':
            assert state['expect_illegal'], ('unexpected illegal', state['last'], board.fen())
        elif a in ('STALEMATE','YOU WIN'):
            assert board.turn==comp_color
            if a=='YOU WIN': assert board.is_checkmate()
            else: assert board.is_stalemate()
            state['end']=a; return None
        elif a=='YOUR MOVE':
            pass
        else:
            raise Exception('unexpected prompt '+a)
        if a!='ILLEGAL' and a!='YOUR MOVE' or (a=='YOUR MOVE' and state['last'] is None):
            assert not (board.is_checkmate() or board.is_stalemate()), ('engine missed end', board.fen(), a)
        if board.ply()>=maxply: return None
        # user move
        legal=list(board.legal_moves)
        state['expect_illegal']=False
        if illegal_tests and rnd.random()<0.15:
            # random pseudo code likely illegal
            fr=rnd.choice(list(chess.SQUARES)); to=rnd.choice(list(chess.SQUARES))
            mv=chess.Move(fr,to)
            ok = mv in legal or chess.Move(fr,to,promotion=chess.QUEEN) in legal
            if not ok:
                state['expect_illegal']=True; state['last']=mv
                return move_code(mv)
        mv=rnd.choice(legal)
        if mv.promotion and mv.promotion!=chess.QUEEN:
            mv=chess.Move(mv.from_square,mv.to_square,promotion=chess.QUEEN)
        board.push(mv); state['last']=mv
        return move_code(mv)
    prog=hp41.parse('chess.src')
    io=IO(script)
    m=hp41.HP41(prog,size=400,io=io)
    try: m.run('CHESS')
    except hp41.Stop: pass
    return board, state, m

if __name__=='__main__':
    side,level,seed=map(int,sys.argv[1:4])
    t=time.time()
    b,s,m=play(side,level,seed)
    st=s['steps']; d=[st[i+1]-st[i] for i in range(len(st)-1)]
    print('ok plies',b.ply(),'end',s['end'],'steps/turn max',max(d) if d else 0,'avg',sum(d)//max(1,len(d)),'%.1fs'%(time.time()-t))
