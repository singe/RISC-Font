cases=[
 ('ls',''),('echo hello','HELLO'),('write a hello',''),('cat a','HELLO'),
 ('write a world',''),('cat a','WORLD'),('ls','A'),('run fib 8','0 1 1 2 3 5 8 13'),
 ('echo hello | grep ell','HELLO'),('echo Abc | grep abc',''),
 ('echo one two | wc','1 2 8'),('echo alpha > log',''),('echo beta >> log',''),
 ('cat log','ALPHA\nBETA'),('cat log | grep beta','BETA'),('set x lovely',''),
 ('echo $x','LOVELY'),('get x','LOVELY'),('false',''),('status','1'),('true',''),
 ('status','0'),('run calc 7+3','10'),('run fib 8 | wc','1 8 17'),('run cp a b',''),
 ('cat b','WORLD'),('rm b',''),('ls','A LOG'),('write sc echo scripted',''),
 ('source sc','SCRIPTED'),('load args','LOADED'),('args some text','4:SOME\n4:TEXT'),
 ('load rwc','LOADED'),('rwc < a','0 1 5'),('unload args','UNLOADED'),('load hello','LOADED'),
 ('hello','HELLO'),('echo 0123456789012345678901234','0123456789012345678901234'),
 ('echo !!','!!'),('cat log','ALPHA\nBETA')]
for i in range(19):
    cases.extend([(f'write a test{i}',''),('cat a',f'TEST{i}'),('echo repeated','REPEATED')])
cases.extend([('cat a','TEST18'),('cat log','ALPHA\nBETA'),('cat a','TEST18')])
assert len(cases)==100

# Second session recreates the two lines of log read by case 99.
sheets=[cases[:49],[('echo alpha > log',''),('echo beta >> log',''),*cases[49:]]]
def positioned(batch):
    slot=0
    for c,out in batch:
        yield slot,c,out
        slot+=1+len(out.splitlines())
    assert slot<=100
