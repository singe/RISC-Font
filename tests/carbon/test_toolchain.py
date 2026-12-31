"""Independent raw-source compile, byte identity, link checks and full-file pipeline."""
from repo_paths import CARBON, TESTS
from pathlib import Path
import subprocess,tempfile,shutil,sys
from userland.compile_tasks import extract
from native import parts,Session,run,display,outline
from capacity import cut_file
zig=['zig'] if shutil.which('zig') else [sys.executable,'-m','ziglang']
print(subprocess.check_output(zig+['cc','--version'],text=True).splitlines()[0])
with tempfile.TemporaryDirectory() as tmp:
    out=Path(tmp)/'cut.elf'
    flags=['-target','riscv32-freestanding','-mcpu=generic_rv32','-ffreestanding',
           '-Oz','-mno-relax','-fno-stack-protector','-fno-sanitize=all','-Wl,-T,stage.ld',
           '-Wl,-e,cut','-Wl,--gc-sections','tasks/cut.c','-o',str(out)]
    subprocess.run(zig+['cc']+flags,cwd=CARBON.parent/'userland',check=True)
    raw=out.read_bytes()
    assert extract(raw,0)==(CARBON.parent/'userland/tasks/cut.bin').read_bytes()
    for offset in [4,18,24,36]:
        changed=bytearray(raw)
        changed[offset]^=1
        try:extract(changed,0)
        except ValueError:continue
        raise AssertionError(offset)
    print('PASS direct Clang invocation matches packed bytes, ELF guards')
writes,data=cut_file()
cmds=writes+['cat f | cut -d: -f2 | lower','cat f | cut -d: -f2 | wc']
groups,screen=parts(cmds)
with Session((CARBON/'Carbon136.ttf').resolve()) as s:
    for cmd,g in zip(cmds,groups,strict=True):
        assert run(s,g)
        if cmd in cmds[-2:]:
            rows=display(s,screen)
            expected=(['amber','coral','olive','azure']*4 if cmd.endswith('lower') else ['16 16 96'])
            assert rows[:len(expected)+1]==['$ '+cmd]+expected
            print('PASS',cmd,outline(s,g[-1:]).points[1].y,'slices')
