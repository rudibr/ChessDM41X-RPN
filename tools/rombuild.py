"""Build HP-41 ROM page / MOD file with FOCAL user code."""
import struct, hp41

LCD = lambda ch: (ord(ch) - 0x40) if 'A' <= ch <= 'Z' else ord(ch)

def encode_instrs(prog):
    """list of byte-lists, one per instruction (NULL separators attached as own instr)."""
    out = []
    prev_num = False
    for ins in prog:
        b = list(hp41.encode([ins]))
        if ins[0] == 'NUM' and prev_num:
            out.append(('NULL', [0x00]))
        out.append((ins, b))
        prev_num = ins[0] == 'NUM'
    return out

def build_page(xrom, header, progs, compile_fn=None, rev='CH1A', mcode=()):
    w = [0] * 4096
    w[0] = xrom
    nf = 1 + len(progs)
    nf += len(mcode)
    w[1] = nf
    fat = 2
    pos = 2 + 2 * nf + 2          # after FAT + terminator
    # header M-code function
    name = header
    for i, ch in enumerate(name):
        v = LCD(ch)
        if i == len(name) - 1:
            v |= 0x80
        w[pos + len(name) - 1 - i] = v
    pos += len(name)
    entry = pos
    w[pos] = 0x3E0                 # RTN
    pos += 1
    w[fat] = (entry >> 8) & 0xF; w[fat + 1] = entry & 0xFF; fat += 2
    if mcode: import nasm
    asms = {}
    for item in mcode:
        mname, text = item[0], item[1]
        pre = item[2] if len(item) > 2 else []
        consts = item[3] if len(item) > 3 else {}
        w[pos:pos + len(pre)] = pre
        pos += len(pre)
        for i, ch in enumerate(mname):
            v = LCD(ch)
            if i == len(mname) - 1: v |= 0x80
            w[pos + len(mname) - 1 - i] = v
        pos += len(mname)
        a = nasm.Asm(pos); a.consts = consts; words = a.assemble(text, 8)
        w[fat] = (pos >> 8) & 0xF; w[fat + 1] = pos & 0xFF; fat += 2
        w[pos:pos + len(words)] = words
        asms[mname] = (pos, a)
        pos += len(words)
    info = []
    for instrs in progs:
        if compile_fn:
            instrs = compile_fn(instrs)
        nbytes = sum(len(b) for _, b in instrs)
        regs = (nbytes + 6) // 7
        first = nbytes - 7 * (regs - 1)
        w[pos] = regs
        w[pos + 1] = 0x200 | (first << 4)
        pos += 2
        start = pos
        w[fat] = 0x200 | ((start >> 8) & 0xF); w[fat + 1] = start & 0xFF; fat += 2
        addrs = []
        for ins, b in instrs:
            addrs.append(pos)
            for k, byte in enumerate(b):
                w[pos] = byte | (0x100 if k == 0 else 0)
                pos += 1
        w[pos - 1] |= 0x200
        assert (w[pos-1] & 0xFF) == 0x2F, 'program must end with END'
        info.append((start, addrs))
        assert pos < 0xFF0, 'page full'
    # revision chars at FFB-FFE (reversed), checksum FFF
    for i, ch in enumerate(rev):
        w[0xFFE - i] = LCD(ch)
    w[0xFFF] = 0
    s = 0
    for x in w[:0xFFF]:
        s += x
        s = (s & 0x3FF) + (s >> 10)
    w[0xFFF] = (-s) & 0x3FF
    build_page.asms = asms
    return w, info

def write_rom(w, path):
    open(path, 'wb').write(struct.pack('<4096H', *w))

def pack_mod_image(w):
    out = bytearray(5120)
    for i in range(0, 4096, 4):
        a, b, c, d = w[i:i + 4]
        j = i // 4 * 5
        out[j] = a & 0xFF
        out[j + 1] = ((a >> 8) & 3) | ((b & 0x3F) << 2)
        out[j + 2] = ((b >> 6) & 0xF) | ((c & 0xF) << 4)
        out[j + 3] = ((c >> 4) & 0x3F) | ((d & 3) << 6)
        out[j + 4] = (d >> 2) & 0xFF
    return bytes(out)

def unpack_mod_image(img):
    w = []
    for j in range(0, 5120, 5):
        b = img[j:j + 5]
        w.append(b[0] | ((b[1] & 3) << 8))
        w.append((b[1] >> 2) | ((b[2] & 0xF) << 6))
        w.append((b[2] >> 4) | ((b[3] & 0x3F) << 4))
        w.append((b[3] >> 6) | (b[4] << 2))
    return w

def fix(s, n):
    s = s.encode('ascii')[:n - 1]
    return s + b'\0' * (n - len(s))

def write_mod(w, path, title, name, version='1.0', author='', comments=''):
    hdr = (fix('MOD1', 5) + fix(title, 50) + fix(version, 10) + fix('', 20) + fix(author, 50)
           + fix('', 100) + fix('', 200) + fix(comments, 255)
           + bytes([2, 0, 0, 0, 1, 0, 1]) + b'\0' * 32)
    assert len(hdr) == 729
    page = (fix(name, 20) + fix(name[:8], 9) + bytes([0x1F, 0, 1, 0, 0, 0, 1])
            + pack_mod_image(w) + b'\0' * 32)
    assert len(page) == 5188
    open(path, 'wb').write(hdr + page)


def compile_rom(instrs):
    """Fill in ROM compiled distances for GTO/XEQ, global links, END."""
    instrs = [(ins, list(b)) for ins, b in instrs]
    addr = []
    a = 0
    for ins, b in instrs:
        addr.append(a); a += len(b)
    labels = {}
    for i, (ins, b) in enumerate(instrs):
        if ins[0] == 'LBL' and not ins[1].startswith('"'):
            n = int(ins[1])
            assert n not in labels, 'duplicate label %d' % n
            labels[n] = addr[i]
    problems = []
    last_global = None
    for i, (ins, b) in enumerate(instrs):
        op = ins[0]
        if op in ('GTO', 'XEQ') and len(ins) == 2 and not ins[1].startswith('"'):
            n = int(ins[1]); t = labels[n]; ja = addr[i]
            if len(b) == 2:
                d = t - (ja + 2)
                if abs(d) > 127:
                    problems.append('short GTO %02d too far (%d) at byte %d' % (n, d, ja))
                    continue
                b[1] = (0x80 if d > 0 else 0) | abs(d)
            else:
                d = t - (ja + 1)
                assert 0 < abs(d) < 4096
                b[0] = (b[0] & 0xF0) | (abs(d) >> 8)
                b[1] = abs(d) & 0xFF
                b[2] = (0x80 if d > 0 else 0) | (n & 0x7F)
        if (op == 'LBL' and ins[1].startswith('"')) or op == 'END':
            if last_global is not None:
                d = addr[i] - last_global
                r, bb = divmod(d, 7)
                b[0] = 0xC0 | (bb << 1) | (r >> 8)
                b[1] = r & 0xFF
            last_global = addr[i]
    if problems:
        raise Exception('\n'.join(problems))
    return instrs
