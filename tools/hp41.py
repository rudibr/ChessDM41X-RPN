"""Minimal HP-41CX FOCAL subset: parser, simulator, .raw encoder."""
import re
from decimal import Decimal as D, getcontext, ROUND_HALF_UP, ROUND_FLOOR
getcontext().prec = 10
getcontext().rounding = ROUND_HALF_UP

NUMRE = re.compile(r'^-?(\d+\.?\d*|\.\d+)(E-?\d+)?$')
ARGOPS = {'RCL', 'STO', 'ST+', 'ST-', 'ST*', 'ST/', 'ISG', 'DSE', 'ARCL', 'FIX',
          'TONE', 'SF', 'CF', 'FS?', 'FC?', 'GTO', 'XEQ', 'LBL', 'VIEW', 'XROM'}


def preprocess(path):
    defs = {}
    out = []
    for line in open(path):
        st = line.strip()
        if st.startswith('#def'):
            _, k, v = st.split(None, 2)
            defs[k] = eval(v.split(';')[0], {}, dict(defs))
            continue
        if not st.startswith('"'):
            st = re.sub(r'\{([^}]*)\}', lambda m: fmtnum(eval(m.group(1), {}, dict(defs))), st)
            st = re.sub(r'@(\w+)', lambda m: '%02d' % defs[m.group(1)] if isinstance(defs[m.group(1)], int) else fmtnum(defs[m.group(1)]), st)
        out.append(st)
    return out, defs


def fmtnum(v):
    if isinstance(v, int):
        return str(v)
    s = ('%.9f' % v).rstrip('0').rstrip('.')
    if s.startswith('0.'):
        s = s[1:]
    if s.startswith('-0.'):
        s = '-' + s[2:]
    return s


def parse(path):
    prog = []
    lines, _ = preprocess(path)
    for line in lines:
        line = line.split(';')[0].strip() if not line.strip().startswith('"') else line.strip()
        if not line:
            continue
        if line.startswith('"'):
            prog.append(('TEXT', line[1:-1]))
            continue
        if NUMRE.match(line):
            prog.append(('NUM', line))
            continue
        parts = line.split()
        op = parts[0]
        if op in ARGOPS and len(parts) > 1:
            if parts[1] == 'IND':
                prog.append((op, 'IND', parts[2]))
            else:
                prog.append((op, parts[1]))
        else:
            prog.append((op,))
    return prog


class Stop(Exception):
    pass


class HP41:
    def __init__(self, prog, size=319, io=None):
        self.p = prog
        self.labels = {}
        for i, ins in enumerate(prog):
            if ins[0] == 'LBL':
                self.labels[ins[1].strip('"')] = i
        self.R = [D(0)] * size
        self.size = size
        self.X = self.Y = self.Z = self.T = D(0)
        self.flags = set()
        self.alpha = ''
        self.rs = []
        self.io = io
        self.steps = 0
        self.lift = True

    def rnd(self, v):
        return +D(v)

    def push(self, v):
        if self.lift:
            self.T, self.Z, self.Y = self.Z, self.Y, self.X
        self.X = self.rnd(v)
        self.lift = True

    def binop(self, f):
        self.X = self.rnd(f(self.Y, self.X))
        self.Y, self.Z = self.Z, self.T
        self.lift = True

    def addr(self, a):
        stk = {'X': 'X', 'Y': 'Y', 'Z': 'Z', 'T': 'T'}
        return stk.get(a, None), (None if a in stk else int(a))

    def regval(self, a):
        if a in ('X', 'Y', 'Z', 'T'):
            return getattr(self, a)
        n = int(a)
        if n >= self.size:
            raise Exception('NONEXISTENT R%d' % n)
        return self.R[n]

    def resolve(self, ins):
        # returns register spec for direct/indirect
        if len(ins) == 3:
            v = self.regval(ins[2])
            n = int(abs(v))
            if n >= self.size:
                raise Exception('NONEXISTENT IND R%d (pc %d)' % (n, self.pc))
            return str(n)
        return ins[1]

    def setreg(self, a, v):
        v = self.rnd(v)
        if a in ('X', 'Y', 'Z', 'T'):
            setattr(self, a, v)
        else:
            n = int(a)
            if n >= self.size:
                raise Exception('NONEXISTENT R%d' % n)
            self.R[n] = v

    def fmt(self, v):
        return str(int(v.to_integral_value(rounding=ROUND_HALF_UP)))

    def isg(self, a, inc):
        v = self.regval(a)
        neg = v < 0
        av = abs(v)
        i = int(av)
        if neg:
            i = -i
        frac = (av - int(av)) * 1000
        fff = int(frac)
        cc = int(((frac - fff) * 100).to_integral_value())
        if cc == 0:
            cc = 1
        sign = 1 if i >= 0 else -1
        i2 = i + cc if inc else i - cc
        newv = D(abs(i2)) + D(fff) / 1000 + D(cc if cc != 1 else 0) / 100000
        if i2 < 0:
            newv = -newv
        self.setreg(a, newv)
        return (i2 > fff) if inc else (i2 <= fff)

    def jump(self, lab):
        if lab not in self.labels:
            raise Exception('NONEXISTENT LBL %s' % lab)
        self.pc = self.labels[lab]

    def run(self, label, maxsteps=10**9):
        self.jump(label)
        self.pc += 1
        self.rs = []
        while True:
            if self.steps > maxsteps:
                raise Exception('too many steps')
            ins = self.p[self.pc]
            self.pc += 1
            self.steps += 1
            op = ins[0]
            skip = False
            if op == 'NUM':
                s = ins[1]
                self.push(D(s))
            elif op == 'TEXT':
                t = ins[1]
                if t.startswith('|-'):
                    self.alpha += t[2:]
                else:
                    self.alpha = t
            elif op == 'LBL':
                pass
            elif op in ('RCL',):
                self.push(self.regval(self.resolve(ins)))
            elif op == 'STO':
                self.setreg(self.resolve(ins), self.X)
            elif op in ('ST+', 'ST-', 'ST*', 'ST/'):
                a = self.resolve(ins)
                r = self.regval(a)
                f = {'ST+': lambda r, x: r + x, 'ST-': lambda r, x: r - x,
                     'ST*': lambda r, x: r * x, 'ST/': lambda r, x: r / x}[op]
                self.setreg(a, f(r, self.X))
            elif op == 'ISG':
                skip = self.isg(self.resolve(ins), True)
            elif op == 'DSE':
                skip = self.isg(self.resolve(ins), False)
            elif op == 'GTO':
                if len(ins) == 3:
                    self.jump(str(int(self.regval(ins[2]))).zfill(2))
                else:
                    self.jump(ins[1].strip('"'))
            elif op == 'XEQ':
                if len(self.rs) >= 6:
                    raise Exception('return stack overflow (would lose return)')
                self.rs.append(self.pc)
                self.jump(ins[1].strip('"'))
            elif op == 'RTN':
                if not self.rs:
                    return
                self.pc = self.rs.pop()
            elif op == 'END':
                return
            elif op in ('+', '-', '*', '/'):
                f = {'+': lambda y, x: y + x, '-': lambda y, x: y - x,
                     '*': lambda y, x: y * x, '/': lambda y, x: y / x}[op]
                self.binop(f)
            elif op == 'MOD':
                self.binop(lambda y, x: y - x * (y / x).to_integral_value(rounding=ROUND_FLOOR))
            elif op == 'Y^X':
                self.binop(lambda y, x: y ** x)
            elif op == '10^X':
                self.X = self.rnd(D(10) ** self.X)
            elif op == 'CHS':
                self.X = -self.X
            elif op == 'ABS':
                self.X = abs(self.X)
            elif op == 'INT':
                self.X = self.X.to_integral_value(rounding='ROUND_DOWN')
            elif op == 'FRC':
                self.X = self.X - self.X.to_integral_value(rounding='ROUND_DOWN')
            elif op == 'SIGN':
                self.X = D(-1) if self.X < 0 else D(1)
            elif op == 'RDN':
                self.X, self.Y, self.Z, self.T = self.Y, self.Z, self.T, self.X
            elif op == 'CLX':
                self.X = D(0); self.lift = False; continue_lift = True
            elif op == '1/X':
                self.X = self.rnd(1 / self.X)
            elif op == 'RND':
                self.X = self.X.to_integral_value(rounding=ROUND_HALF_UP)
            elif op == 'X<>Y':
                self.X, self.Y = self.Y, self.X
            elif op in ('X=Y?', 'X#Y?', 'X<Y?', 'X>Y?', 'X<=Y?'):
                x, y = self.X, self.Y
                c = {'X=Y?': x == y, 'X#Y?': x != y, 'X<Y?': x < y,
                     'X>Y?': x > y, 'X<=Y?': x <= y}[op]
                skip = not c
            elif op in ('X=0?', 'X#0?', 'X<0?', 'X>0?', 'X<=0?'):
                x = self.X
                c = {'X=0?': x == 0, 'X#0?': x != 0, 'X<0?': x < 0,
                     'X>0?': x > 0, 'X<=0?': x <= 0}[op]
                skip = not c
            elif op == 'SF':
                self.flags.add(int(ins[1]))
            elif op == 'CF':
                self.flags.discard(int(ins[1]))
            elif op == 'FS?':
                skip = int(ins[1]) not in self.flags
            elif op == 'FC?':
                skip = int(ins[1]) in self.flags
            elif op == 'REGMOVE':
                x = self.X
                s = int(x)
                fr = (x - s) * 1000000
                fr = int(fr.to_integral_value())
                d, n = fr // 1000, fr % 1000
                if n == 0:
                    n = 1
                if max(s, d) + n > self.size:
                    raise Exception('REGMOVE NONEXISTENT')
                blk = self.R[s:s + n]
                self.R[d:d + n] = blk
            elif op == 'PSIZE':
                n = int(self.X)
                if n > self.size:
                    self.R += [D(0)] * (n - self.size)
                self.size = n
                self.R = self.R[:n]
            elif op == 'FIX':
                pass
            elif op in ('TONE', 'BEEP'):
                pass
            elif op == 'CLA':
                self.alpha = ''
            elif op == 'ARCL':
                self.alpha += self.fmt(self.regval(self.resolve(ins)))
            elif op == 'XTOA':
                self.alpha += chr(int(self.X))
            elif op == 'AVIEW':
                if self.io:
                    self.io.view(self.alpha)
            elif op == 'PROMPT':
                v = self.io.prompt(self.alpha)
                if v is None:
                    raise Stop()
                self.push(D(v))
            else:
                raise Exception('unknown op %r' % (ins,))
            if op not in ('CLX', 'STO'):
                self.lift = True
            if skip:
                self.pc += 1


# ---------------- encoder -----------------
SINGLE = {'+': 0x40, '-': 0x41, '*': 0x42, '/': 0x43, 'X<Y?': 0x44, 'X>Y?': 0x45,
          'X<=Y?': 0x46, 'MOD': 0x4B, 'Y^X': 0x53, 'CHS': 0x54, '10^X': 0x57,
          'ABS': 0x61, 'X#0?': 0x63, 'X>0?': 0x64, 'X<0?': 0x66, 'X=0?': 0x67,
          'INT': 0x68, 'FRC': 0x69, 'X<>Y': 0x71, 'X=Y?': 0x78, 'X#Y?': 0x79,
          'SIGN': 0x7A, 'RND': 0x6E, 'RDN': 0x75, 'CLX': 0x77, '1/X': 0x60, 'R^': 0x74, 'X<=0?': 0x7B, 'AVIEW': 0x7E, 'STOP': 0x84, 'RTN': 0x85,
          'BEEP': 0x86, 'CLA': 0x87, 'PROMPT': 0x8E}
POST = {'RCL': 0x90, 'STO': 0x91, 'ST+': 0x92, 'ST-': 0x93, 'ST*': 0x94, 'ST/': 0x95,
        'ISG': 0x96, 'DSE': 0x97, 'ARCL': 0x9B, 'FIX': 0x9C, 'TONE': 0x9F,
        'SF': 0xA8, 'CF': 0xA9, 'FS?': 0xAC, 'FC?': 0xAD}
XROM = {'PSIZE': 30, 'REGMOVE': 35, 'XTOA': 47}   # XROM 25,nn (X-Functions)
STK = {'T': 0x70, 'Z': 0x71, 'Y': 0x72, 'X': 0x73, 'L': 0x74}


def postfix(a, ind=False):
    v = STK[a] if a in STK else int(a)
    return v | (0x80 if ind else 0)


def encode(prog):
    out = []
    prev_num = False
    for ins in prog:
        op = ins[0]
        b = []
        if op == 'NUM':
            if prev_num:
                out.append(0x00)
            s = ins[1]
            neg = s.startswith('-')
            s = s.lstrip('-')
            mant, _, exp = s.partition('E')
            for ch in mant:
                b.append(0x1A if ch == '.' else 0x10 + int(ch))
            if neg:
                b.append(0x1C)
            if exp:
                b.append(0x1B)
                if exp.startswith('-'):
                    exp = exp[1:]
                    for ch in exp:
                        b.append(0x10 + int(ch))
                    b.append(0x1C)
                else:
                    for ch in exp:
                        b.append(0x10 + int(ch))
        elif op == 'TEXT':
            t = ins[1]
            cs = [0x7F] + [ord(c) for c in t[2:]] if t.startswith('|-') else [ord(c) for c in t]
            b = [0xF0 + len(cs)] + cs
        elif op == 'LBL':
            a = ins[1]
            if a.startswith('"'):
                nm = a.strip('"')
                b = [0xC0, 0x00, 0xF0 + len(nm) + 1, 0x00] + [ord(c) for c in nm]
            else:
                n = int(a)
                b = [0x01 + n] if n <= 14 else [0xCF, n]
        elif op == 'GTO':
            if len(ins) == 3:
                b = [0xAE, postfix(ins[2])]
            else:
                n = int(ins[1])
                b = [0xB1 + n, 0x00] if n <= 14 else [0xD0, 0x00, n]
        elif op == 'XEQ':
            b = [0xE0, 0x00, int(ins[1])]
        elif op == 'END':
            b = [0xC0, 0x00, 0x2F]
        elif op in SINGLE:
            b = [SINGLE[op]]
        elif op == 'XROM':
            r, f = map(int, ins[1].split(','))
            b = [0xA0 + (r >> 2), ((r & 3) << 6) | f]
        elif op in XROM:
            f = XROM[op]
            b = [0xA0 + (25 >> 2), ((25 & 3) << 6) | f]
        elif op in POST:
            ind = len(ins) == 3
            a = ins[2] if ind else ins[1]
            if op in ('RCL', 'STO') and not ind and a not in STK and int(a) <= 15:
                b = [(0x20 if op == 'RCL' else 0x30) + int(a)]
            else:
                b = [POST[op], postfix(a, ind)]
        else:
            raise Exception('cannot encode %r' % (ins,))
        out += b
        prev_num = (op == 'NUM')
    return bytes(out)


def listing(prog):
    lines = []
    for i, ins in enumerate(prog, 1):
        op = ins[0]
        if op == 'NUM':
            s = ins[1]
        elif op == 'TEXT':
            t = ins[1]
            s = '"├' + t[2:] + '"' if t.startswith('|-') else '"' + t + '"'
        else:
            s = ' '.join(ins)
        s = s.replace('X#Y?', 'X≠Y?').replace('X#0?', 'X≠0?').replace('X<=Y?', 'X≤Y?').replace('X<=0?', 'X≤0?')
        lines.append('%03d %s' % (i, s) if op != 'LBL' else '%03d▸%s' % (i, s))
    return '\n'.join(lines)
