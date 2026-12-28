"""Deterministic typed input. Each 128-byte pair crosses a pipe boundary."""
pipeline='cat big | lower | grep hello > result'
def fixture():
    # One match crosses offsets 63/64, another crosses 191/192.
    lines=[]
    for i in range(8):
        token='HeLLo' if i%2==0 or i==1 else 'WoRLd'
        lines += [f'{i:02d}'+('AbCd'*15)+token+'X'*12, ('HeLLo' if i==7 else 'other')+'Y'*42]
    data=('\n'.join(lines)+'\n').encode()
    assert len(data)==1024
    setup=['echo '+s+(' >> src' if i else ' > src') for i,s in enumerate(lines)]
    setup+=['cp src big']+['append src big']*7
    return setup,data*8
