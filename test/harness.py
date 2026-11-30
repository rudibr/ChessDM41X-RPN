import hp41, chess, random, sys
from decimal import Decimal as D

B=40
def sq_to_q(sq):  # python-chess square -> register
    f=chess.square_file(sq)+1; r=chess.square_rank(sq)+1
    return B+9*r+f
def q_to_sq(q):
    u=q-41; r=u//9; f=u-9*r+1
    return chess.square(f-1,r-1)
def code_to_move(c):
    c=int(c); a,b=divmod(c,100)
    return chess.square(a//10-1,a%10-1), chess.square(b//10-1,b%10-1)
def move_code(m):
    f=lambda s: (chess.square_file(s)+1)*10+chess.square_rank(s)+1
    return f(m.from_square)*100+f(m.to_square)

class IO:
    def __init__(s, script): s.script=script; s.log=[]
    def view(s,a): s.log.append(('V',a))
    def prompt(s,a):
        s.log.append(('P',a))
        return s.script(a)

def boot(side, level):
    prog=hp41.parse('chess.src')
    answers=[side,level]
    io=IO(lambda a: answers.pop(0) if answers else None)
    m=hp41.HP41(prog,size=400,io=io)
    try: m.run('CHESS')
    except hp41.Stop: pass
    return m, io
