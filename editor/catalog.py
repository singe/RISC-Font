"""Build-time input grammar. Each yield is (typed body, guest transcript).
No answers belong here. Add a rule for a new expression and rebuild."""
def commands():
    for n in range(1,13):
        for suffix in ('', ' | wc'):
            command = f'run fib {n}{suffix}'
            yield command, command
            yield command[4:], command
    for a in range(10):
        yield f'sum {a}', f'sum {a}'
        for op in '+-':
            for b in range(10):
                expr = f'calc {a}{op}{b}'
                yield 'run '+expr, 'run '+expr
                yield expr, 'run '+expr
    for word in ('HI','HELLO','FONT','SHELL','RISC','HELLO WORLD'):
        for tail in ('',' | wc',' | grep '+word.split()[0]):
            command = 'echo '+word+tail
            yield command, command
    for command in (
        'programs','ls','false;status','true;status','set x 7;get x',
        'write f HI;ls','write f HI;cat f','write f HELLO;run wc f',
        'write f HI;run cp f g;cat g','write f HI;run cp f g;ls',
        'echo FONT > log;echo SHELL >> log;cat log | grep FONT',
        'run fib 8 > seq;cat seq | wc',
    ):
        yield command, command
