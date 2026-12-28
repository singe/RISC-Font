"""Ordered writer IDs. One slot/column has five distinct cache identities."""
from itertools import permutations
def packed(seq):
    n=0
    for digit in seq:n=8*n+digit
    return n
def fold(n):return (n+n//128)%256
def alphabet():
    table={}
    for order in permutations(range(5)):
        table.setdefault(fold(packed(order)),order)
    codes=[c for c in range(32,127) if c!=59]
    return dict(zip(codes,list(table.values())[:len(codes)],strict=True))
BOOK=alphabet()
