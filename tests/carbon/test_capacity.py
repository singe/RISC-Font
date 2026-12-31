"""Qt offscreen acceptance. Type every key and verify real cursor and pixels."""
from repo_paths import CARBON, TESTS
from capacity import volume,wrap
from statistics import median
import math
exec(open(TESTS/'carbon/test_qt.py').read().split("if sys.argv[-1]=='unix'")[0])
cmds,rows=volume()
mode=sys.argv[1]
if mode=="division":
    from fixture import fixture,pipeline
    batch=[(cmd,[]) for cmd in fixture()[0]]+[("stat big",["big 8192 43"]),(pipeline,[]),("status",["0"]),("stat result",["result 3584 19"]),("fsck",["OK"])]
elif mode=="disk":
    from capacity import cabinet
    batch=cabinet()[0]
elif mode=="paged":
    from capacity import cut_file
    writes,data=cut_file()
    batch=[(c,[]) for c in writes]+[
        ("cat f | fields -o, 1,2 | wc",["16 16 144"]),
        ("fields 1-2 f | fields 2 | wc",["16 16 96"]),
        ("fields 1-2 f",[x.split(':',2)[0]+':'+x.split(':',2)[1] for x in data.decode().splitlines()]),
        ("fields -s 2 f | lower > g",[]),("wc g",["16 16 96"])]
    numbered=[str(i)+':'+s.split(':')[1].lower() for i,s in enumerate(data.decode().splitlines(),1)]
    batch += [("table -n -l 2 f",numbered),("table -n -l 2 f",numbered),
              ("cat f | table -n -l 2 | wc",["16 16 135"]),
              ("table 2 f | lower | wc",["16 16 96"])]
elif mode=="cut":
    from capacity import cut_file
    writes,data=cut_file()
    batch=[(c,[]) for c in writes]+[
        ("cut -d: -f2 f | paste -sd,",wrap(','.join(['AMBER','CORAL','OLIVE','AZURE']*4))),
        ("cut -d: -f2 f | nl -ba -w1 -s:",[f'{i+1}:{word}' for i,word in enumerate(['AMBER','CORAL','OLIVE','AZURE']*4)]),
        ("printf %s:%s hello font",['hello:font']),
        ("basename /a/hello | upper",['HELLO']),
        ("expr length typography",['10']),
        ("cat f | cut -d: -f2 | lower",["amber","coral","olive","azure"]*4),
        ("cat f | cut -d: -f2 | wc",["16 16 96"]),
        ("cut -d : -f 2 f | lower > g",[]),("wc g",["16 16 96"]),
        ("cat f | cut -d: -f0",[]),("status",["2"]),
        ("cut -d: -f3 f | wc",["16 16 880"])]
elif mode=="common":
    from capacity import common_file
    writes,data=common_file()
    lines=[x for x in data.lower().decode().splitlines() if 'hello' in x]
    batch=[(c,[]) for c in writes]+[
        ('cat f | lower | grep hello > g',[]),('wc g',['3 3 276']),
        ('cat g',[r for x in lines for r in wrap(x)]),
        ('rev f | rev | cat > g',[]),('wc g',['16 16 1524']),
        ('tail -n 2 f|tr V v|wc',['2 2 180']),
        ('cat f | lower | grep hello',[r for x in lines for r in wrap(x)]),
        ('status',['0']),('lower f | grep hello | wc',['3 3 276']),
        ('pump f | grep V | tally',['180 14930']),
        ('cat f | upper | wc',['16 16 1524']),
        ('cat f|lower|grep absent',[]),('status',['1'])]
elif mode=='jobs':
    batch=[(cmd,[]) for cmd in cmds]+[
        ('pump f | tally | tally',['12 550']),
        ('lower f | upper | tally',['1524 113092']),
        ('lower < f | tally',['1524 158276']),
        ('tally f',['1524 113092']),
        ('lower f | upper | lower',[row.lower() for row in rows]),
        ('status',['0'])]
elif mode=='capacity':
    batch=[(cmd,[]) for cmd in cmds]+[('cat f',rows),('echo x >> f',['REDIR FULL']),('cat f',rows)]
elif mode=="robin":
    from capacity import round_robin
    batch=round_robin()
elif mode=="context":
    from capacity import context_pairs
    batch=context_pairs()
elif mode=="pressure":
    from capacity import pressure
    batch=pressure()
elif mode=="pipeline":
    from capacity import pipeline
    batch=pipeline()
elif mode=='processing':
    from capacity import processing
    batch=processing()
elif mode=='long':
    batch=[('echo '+f'{i:03d}'+chr(65+i)*120,wrap(f'{i:03d}'+chr(65+i)*120)) for i in range(20)]
else:raise ValueError(mode)
for n,(cmd,result) in enumerate(batch,1):
    for j,key in enumerate(cmd+';',1):
        before=time.perf_counter_ns()
        QTest.keyClicks(w,key);app.processEvents()
        measurements.append((n,j,key,time.perf_counter_ns()-before))
        x=2 if key==';' else j+2
        # Qt absorbs a trailing space at a soft line boundary.
        if mode in ("capacity","processing","pipeline","pressure","context","robin","jobs","common","cut","paged","disk") and n<=(11 if mode=="disk" else 15) and j in (104,105):x-=1
        rect=w.cursorRect()
        assert (rect.x(),rect.y())==(4+x%35*24,4+x//35*40),(n,j,rect)
        if mode=='long' and n==1 and j==128:snap(0,'long-draft')
    body+=cmd+';'
    assert w.toPlainText()==PREFIX+body+STOP+markers
    history[:0]=wrap('$ '+cmd)+result
    r=snap()
    for k in range(min(10,len(history))):
        assert r(k+1)==history[k],(n,k,r(k+1),history[k])
    if mode=="disk" and n==46:snap(0,"full-disk")
    if mode=="paged" and n==22:snap(0,"table")
    if mode=="paged" and n==18:snap(0,"paged")
    if cmd=="cut -d: -f2 f | nl -ba -w1 -s:":snap(0,"cut")
    if mode=="common" and cmd=="cat g":snap(0,"common")
    if mode=="jobs" and cmd=="tally f":snap(0,"jobs")
    if cmd=="pump f | lower | tally":snap(0,"robin")
    if cmd=="pump f | tally" and n==17:snap(0,"context")
    if cmd=="pump f | lower":snap(0,"lower")
    if cmd=="cat f | grep V | cat":snap(0,"pressure")
    if cmd=="cat f | grep V | wc":snap(0,"pipeline")
    if cmd=='cat g':snap(0,'processed')
    if cmd=='cat f' and n==17:snap(0,'volume')
for i in range(0,min(H,len(history)),10):
    r=snap(i+1)
    for j in range(i,min(i+10,len(history),H)):
        assert r(j+1)==history[j],(j,r(j+1),history[j])
with open(run_dir/component(mode+os.environ.get('RUN_SUFFIX','')+'-keys.csv'),'w') as f:
    log=csv.writer(f);log.writerow(['command','column','key','ns']);log.writerows(measurements)
for keytype in (False,True):
    times=sorted(t/1e6 for n,j,key,t in measurements if (key==';')==keytype)
    print(mode,'commit' if keytype else 'typing',len(times),median(times),times[math.ceil(.95*len(times))-1],flush=True)
