"""Install an independently compiled app in an unchanged shell firmware.
Repack the ROM, then prove the actual stock FreeType glyph executes new code.
"""
from repo_paths import ROOT
if __name__ == '__main__':
    import os
    os.chdir(ROOT)
import json,sys,subprocess,tempfile,hashlib
from pathlib import Path
from verify import trial
def main():
    orig=json.loads((ROOT/'terminal/rom-manifest.json').read_text())
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)
        src=p/'probe.c'
        src.write_text('#include "'+str(ROOT/'include/api.h')+'"\n'
            'APP_ENTRY int app_main(const struct RiscAPI *api,const char *args){'
            'if(api->version!=1)return 99;api->puts("NEW ");api->puts(args);'
            "api->putc('\\n');return 23;}\n")
        subprocess.run([sys.executable,'tools/build_rom.py','--output-dir',str(p),'--firmware',ROOT/'terminal/shell.elf',
                        '--app',f'probe={src}','--app','calc=userland/apps/calc.c'],check=True)
        m=json.loads((p/'rom-manifest.json').read_text())
        sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
        assert m['firmware']==orig['firmware']
        assert sha(p/'shell.elf')==sha(ROOT/'terminal/shell.elf')
        assert sha(p/'shell.bin')==sha(ROOT/'terminal/shell.bin')
        assert m['applications'][1]['base']!=orig['applications'][2]['base']
        font=p/'repack.ttf';rom=p/'rom.bin'
        subprocess.run([sys.executable,'font/build_font.py','--guest',str(rom),'--manifest',str(p/'rom-manifest.json'),'--output',str(font)],check=True)
        cases=[('programs',b'probe calc\n'),('run probe hello;status',b'NEW hello\n23\n'),('run calc 8+9;run probe OK;status',b'17\nNEW OK\n23\n'),('run fib 8;status',b'NO APP\n127\n')]
        results=[trial(c,font=font,guest=rom,expected=e) for c,e in cases]
        report=dict(firmware_sha256=m['firmware']['sha256'],firmware_elf_sha256=sha(p/'shell.elf'),
                    original_apps=orig['applications'],repacked_apps=m['applications'],tests=results)
        Path('repack-results.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))
        print('PASS: new application, relocated calc, removed fib, unchanged firmware, stock FreeType')
if __name__=='__main__':main()
