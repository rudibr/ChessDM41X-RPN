import hp41, rombuild, sys
src = sys.argv[1] if len(sys.argv) > 1 else 'chess.src'
p = hp41.parse(src)
ins = rombuild.encode_instrs(p)
w, info = rombuild.build_page(13, '-CHESS', [ins], compile_fn=rombuild.compile_rom)
rombuild.write_rom(w, 'chess.rom')
rombuild.write_mod(w, 'CHESS.MOD', 'Chess for HP-41CX', 'CHESS', version='1.0', author='Claude', comments='XEQ "CHESS". Needs SIZE>=179 free regs.')
print('program bytes', sum(len(b) for _, b in ins), 'end word', hex(max(a for a in info[0][1])))
