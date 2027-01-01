"""One workload for QPlainTextEdit and Neon. Only copy visible transfer rows."""
from font.layout import ORDINARY, STOP, W

DIGITS = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
BATCH = 70
TOTAL = 1000
GENERATIONS = (TOTAL+BATCH-1)//BATCH
REPEATS = 3


def record(i):
    high, low = divmod(i, len(DIGITS))
    return DIGITS[high]+DIGITS[low]


def append(i):
    return 'appendln a '+record(i)


def previous(out, generation, blank):
    return blank if generation == 1 else out/f'g{generation-1}-roll.txt'


def exercise(generation, phase, source, target, report, check, issue, paste, save, capture, document, screen):
    start = min((generation-1)*BATCH, TOTAL)
    end = min(generation*BATCH, TOTAL)
    report.update(generation=generation, records=end, source_bytes=source.stat().st_size)
    if phase == 'fill':
        if start:
            check('$ restore', 'RESTORED')
            issue('fsck', 'OK')
            issue('stat a', f'a {3*start} {(3*start+191)//192}')
        if start < end:
            paste(''.join(append(i)+';' for i in range(start,end-1)))
            issue(append(end-1))
        issue('stat a', f'a {3*end} {(3*end+191)//192}')
        issue('fsck', 'OK')
        save(target)
        body = target.read_text().split(STOP)[0][1:]
        slots = sum((len(c)+W-1)//W for c in body.split(';'))
        assert slots <= ORDINARY, slots
        report['slots'] = slots
    elif phase == 'roll':
        check('$ fsck', 'OK', '$ stat a', f'a {3*end} {(3*end+191)//192}')
        issue('roll')
        body = capture('roll')
        assert capture('roll') == body  # scroll and repaint
        target.write_text(document(body))
        report['transfer_chars'] = len(body)
        if generation > GENERATIONS:
            assert target.read_bytes() == previous(target.parent,generation,None).read_bytes()
    else:
        check('$ restore','RESTORED')
        issue('fsck','OK')
        issue('stat a','a 3000 16')
        # Read every byte through guest commands and decoded screen pixels.
        # Each 40-line slice fits the 48-row UART.
        actual = []
        for i in range(0,TOTAL,40):
            paste(f'dd a tmp {3*i} 120;cat tmp;')
            lines = screen(41)
            assert lines[0] == '$ cat tmp', lines[:3]
            actual.extend(lines[1:])
        assert actual == [record(i) for i in range(TOTAL)], actual[:10]
        issue('fsck','OK')
        save(target)
    report['bytes'] = target.stat().st_size
