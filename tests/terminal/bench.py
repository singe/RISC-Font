"""Measure lazy runtime decoder cache vs fresh decode using stock FreeType.
Both fonts use identical ROM, transport, guest budget and external payload.
"""
from repo_paths import ROOT
if __name__ == '__main__':
    import os
    os.chdir(ROOT)
import hashlib,json,statistics,subprocess,sys,tempfile
from pathlib import Path
from terminal.render import Session
from verify import native,expected_pixels
from runtime_tests import asm_payload
FONT=ROOT/'terminal/RISC-Font-v10.ttf'
def main():
    before=hashlib.sha256(FONT.read_bytes()).hexdigest();report=[]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);uncached=p/'uncached.ttf'
        subprocess.run([sys.executable,'font/build_font.py','--no-cache','--output',str(uncached)],check=True,stdout=subprocess.DEVNULL)
        for n in (100,300,600):
            b=asm_payload(f'li t0,{n}\nloop: addi t0,t0,-1\nbnez t0,loop\nli a0,42\nret',p)
            out,steps=native('load;exec;status',payload=b);assert out==b'LOADED\n42\n'
            row=dict(iterations=n,runtime_steps=2*n+3,total_guest_steps=steps)
            for label,path in [('cached',FONT),('uncached',uncached)]:
                times=[]
                try:
                    with Session(font=path) as session:
                        for i in range(12):
                            _,lit,ms,v=session.draw('load;exec;status',payload=b)
                            assert lit==expected_pixels(out)
                            if i>=2:times.append(ms)
                    row[label]=dict(median_ms=round(statistics.median(times),3),min_ms=round(min(times),3),max_ms=round(max(times),3),runs=len(times))
                except RuntimeError as e:row[label]=dict(error=str(e))
            if 'median_ms' in row['cached'] and 'median_ms' in row['uncached']:
                row['speedup']=round(row['uncached']['median_ms']/row['cached']['median_ms'],3)
            report.append(row);print(row)
    after=hashlib.sha256(FONT.read_bytes()).hexdigest();assert before==after
    Path('bench-results.json').write_text(json.dumps(dict(font_sha256=before,comparisons=report),indent=2)+'\n')
if __name__=='__main__':main()
