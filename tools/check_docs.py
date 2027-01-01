"""Check the editor manual against the checkout using only the standard library."""
import ast
import json
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / 'docs'
CHAPTERS = ('README getting-started shell commands bridge userspace architecture font-io cpu kernel '
            'scheduler paging filesystem programming abi syscalls compiler limits '
            'maintenance testing').split()


def chapters():
    return {name: (DOCS / (name + '.md')).read_text(encoding='utf8') for name in CHAPTERS}


def check():
    pages = chapters()
    links = 0
    for name, body in pages.items():
        if name != 'README':
            assert f']({name}.md)' in pages['README'], f'No index link to {name}'
            assert '](README.md)' in body, f'No return link in {name}'
        for dest in re.findall(r'\]\(([^)]+)\)', body):
            if dest.startswith('https://'):
                continue
            path = (DOCS / dest).resolve()
            assert ROOT in path.parents and path.exists(), (name, dest)
            links += 1

    tree = ast.parse((ROOT / 'font/guide.py').read_text())
    groups = next(ast.literal_eval(n.value) for n in tree.body
                  if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'GROUPS')
    expected = [(k, ' '.join(v.replace('|', ' or ').split()))
                for g in groups.values() for k, v in g.items()]
    rows = re.findall(r'^\| `([^`]+)` \| `([^`]+)` \|', pages['commands'], re.M)
    assert rows == expected, ('Update commands.md', set(rows) ^ set(expected))

    api = (ROOT / 'include/api.h').read_text()
    ops = re.search(r'enum\s*\{(RS_OPEN=[^}]+)\}', api).group(1)
    assert ops.startswith('RS_OPEN=1,') and ops.count('=') == 1
    calls = re.findall(r'^\| (\d+) \| (RS_\w+) \|', pages['syscalls'], re.M)
    assert calls == [(str(i), op.strip()) for i, op in
                     enumerate(ops.replace('=1', '').split(','), 1)], 'Update syscalls.md'

    table = json.loads((ROOT / 'copy/banks.json').read_text())['table']
    assert table == dict(id=53, bytes=1860, pages=3, bounds=[0, 496, 1188, 1860]), 'Update paging.md'
    pool = json.loads((ROOT / 'copy/pool.json').read_text())
    for field in ('instructions', 'distinct', 'index_cells', 'used_cells', 'available_cells'):
        assert f'{pool[field]:,}' in pages['cpu'], 'Update CPU pool figures'
    image = (ROOT / 'examples/pipeline-stage/lower.rfx').read_bytes()
    assert len(image) == 180 and struct.unpack_from('<4sI', image) == (b'RFX4', 164), 'Update abi.md'
    line = 'cat /data/big | ./lower | ./grep hello > /tmp/result;'
    assert line in (ROOT / 'examples/multi-stage/fixtures/Pipeline.txt').read_text()
    assert line in pages['architecture'] and len(line) - 1 == 52
    print(f'{len(pages)} chapters, {links} local links, {len(rows)} help entries, '
          f'{len(calls)} system calls and reference data checked')


if __name__ == '__main__':
    check()
