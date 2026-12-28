cases=[
 ('ls',''),('echo hello','hello'),('write a hello',''),('cat a','hello'),
 ('write a world',''),('cat a','world'),('ls','a'),('run fib 8','0 1 1 2 3 5 8 13'),
 ('echo hello | grep ell','hello'),('echo Abc | grep abc',''),
 ('echo one two | wc','1 2 8'),('echo alpha > log',''),('echo beta >> log',''),
 ('cat log','alpha\nbeta'),('cat log | grep beta','beta'),('set x lovely',''),
 ('echo $x','lovely'),('get x','lovely'),('false',''),('status','1'),('true',''),
 ('status','0'),('run calc 7+3','10'),('run fib 8 | wc','1 8 17'),('run cp a b',''),
 ('cat b','world'),('rm b',''),('ls','a log'),('write sc echo scripted',''),
 ('source sc','scripted'),('load args','LOADED'),('args some text','4:some\n4:text'),
 ('load rwc','LOADED'),('rwc < a','0 1 5'),('unload args','UNLOADED'),('load hello','LOADED'),
 ('hello','HELLO'),('echo 0123456789012345678901234','0123456789012345678901234'),
 ('echo !!','!!'),('cat log','alpha\nbeta')]
for i in range(19):
    cases.extend([(f'write a test{i}',''),('cat a',f'test{i}'),('echo repeated','repeated')])
cases.extend([('cat a','test18'),('cat log','alpha\nbeta'),('cat a','test18')])
assert len(cases)==100

# Reported transcript, then prove that both names can coexist independently.
filename_cases=[
 ('echo goo goo ','goo goo'),('echo foo bar > baz',''),('ls','baz'),
 ('cat baz','foo bar'),('echo baz quux >> baz',''),('cat BAZ','ERR'),
 ('ls','baz'),('cat BAZ','ERR'),('cat BAZ','ERR'),('rm BAZ','ERR'),
 ('status','1'),('cat baz','foo bar\nbaz quux'),('echo Upper > BAZ',''),
 ('ls','baz BAZ'),('cat BAZ','Upper'),('rm BAZ',''),('ls','baz'),
 ('cat baz','foo bar\nbaz quux'),('rm baz',''),('ls','')]
