"""Audit cache identities, the GSUB encoder and FreeType's in-font decoder."""
from repo_paths import TESTS
from carbon.run_results import output_dir
from itertools import permutations
from fontTools.ttLib import TTFont
from font.codec128 import BOOK,fold,packed
from font.layout import ORDINARY as N,W,H,BAND,TILES,EXTRA
from native import Session,parts,here,run,display,shape,PREFIX,STOP,markers,json
font=here/'Carbon136.ttf'
def counts(path,writers,readers,tiles):
    with TTFont(path) as f: total=f['maxp'].numGlyphs
    slices=N*(26 if path!=font else EXTRA)
    return dict(total=total,writers=writers,readers=readers,tiles=tiles,slices=slices,
                other=total-writers-readers-tiles-slices,free=65535-total,bytes=path.stat().st_size)
before=counts(TESTS/'carbon/fixtures/Redirect127.ttf',N*W*14,N*30,N*H)
after=counts(font,N*(W+1)*5,N*2,N*((H+BAND-1)//BAND)*TILES)
assert (before['total'],after['total'])==(65506,50629)
chars=list(map(chr,BOOK))
assert len(BOOK)==94 and len({fold(packed(x)) for x in BOOK.values()})==94
# Test every possible chunk length under Qt shaping, including all 29 columns.
ids=shape(*(PREFIX+'x'*n+';'+STOP+markers for n in range(1,W+1)))
def order(group):
    base=min(group)
    assert sorted(group)==list(range(base,base+5))
    return tuple(x-base for x in group)
for n,g in enumerate(ids,1):
    for i in range(n): assert order(g[1+5*i:6+5*i])==BOOK[120]
    assert order(g[1+5*n:6+5*n])==BOOK[64+n]
groups,screen=parts(chars)
seen=set()
with Session(font) as s:
    for c,g in zip(chars,groups,strict=True):
        assert order(g[:5])==BOOK[ord(c)]
        assert not seen.intersection(g)
        seen.update(g)
        assert run(s,g),repr(c)
    for g in reversed(groups):assert run(s,g)
# Give all 120 possible orders to a new reader. Unassigned orders are
# rejected even if they share the folded lookup index of a valid one.
g=groups[0]
first=sorted(g[:5])
for seq in permutations(range(5)):
    with Session(font) as s:
        ok=run(s,[first[i] for i in seq]+g[5:])
        assert ok==(seq in BOOK.values()),seq
for i in range(10):
    with Session(font) as s:
        assert not run(s,g[:i]+g[i+1:])
        assert run(s,g)
result=dict(before=before,after=after,reclaimed=before['total']-after['total'],
            codes=len(BOOK),unused_orders=120-len(BOOK),lengths=W,omission_retries=10)
(output_dir('carbon','native')/'glyph-budget.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS',result)
