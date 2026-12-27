"""Distinct 32-cell rows and exact boundary workloads."""
def wrap(text):
    return [text[i:i+32].rstrip() for i in range(0,len(text),32)]
def volume():
    # 15*96 + 84 = 1524 bytes, 48 visible rows.
    rows=[f'{i:02d}'+chr(65+i%26)*(30 if i%3!=2 else (17 if i==47 else 29)) for i in range(48)]
    commands=['echo '+''.join(rows[i:i+3])+' >> f' for i in range(0,48,3)]
    assert sum(len(c)-9 for c in commands)==1524
    return commands,rows

def processing():
    commands,rows=volume()
    return [(cmd,[]) for cmd in commands]+[
        ('wc f',['16 16 1524']),('grep -c V f',['2']),
        ('sed s/V/Z/g f > g',[]),('wc g',['16 16 1524']),
        ('cat g',sum((wrap(''.join(rows[i:i+3]).replace('V','Z')) for i in range(0,48,3)),[]))]
