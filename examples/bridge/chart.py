"""Plot saved successor size and fresh-process measurements without optional packages."""
import json
from math import ceil
from statistics import median


def plot(directory, last):
    engine = directory.name
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 630">',
           '<rect width="840" height="630" fill="#101827"/>',
           '<g font-family="sans-serif" fill="#dbeafe" font-size="14">',
           f'<text x="40" y="36" font-size="21">Groundhog Day / {engine} / 1,000 appends</text>',
           '<text x="40" y="62">Each point is one generation. The last three repeat the same disk.</text>']
    def load(i, phase):
        return json.loads((directory/f'g{i}-{phase}.json').read_text())
    fills = [load(i,'fill') for i in range(1,last+1)]
    rolls = [load(i,'roll') for i in range(1,last+1)]
    keys = [a['keys_ms']+b['keys_ms'] for a,b in zip(fills,rolls)]
    series = [('Successor sheet · bytes', [r['bytes'] for r in rolls]),
              ('Cold open of successor · seconds', [r['open_seconds'] for r in fills[1:]+[load(last+1,'verify')]]),
              ('Ordinary typing · median ms', list(map(median,keys)))]
    for j,(label,data) in enumerate(series):
        y = 208+j*177
        top = ceil(max(data)*10)/10 or 1
        svg.append(f'<text x="40" y="{y-116}">{label}</text>')
        for tick in (0,0.5,1):
            h = y-94*tick
            svg.append(f'<path d="M90 {h}H800" stroke="#334155"/>')
            svg.append(f'<text x="78" y="{h+4}" text-anchor="end">{top*tick:g}</text>')
        points = []
        for k,value in enumerate(data):
            x = 90+710*k/(last-1)
            h = y-94*value/top
            points.append(f'{x},{h}')
            svg.append(f'<circle cx="{x}" cy="{h}" r="4" fill="#5eead4"><title>{k+1} · {value:.3f}</title></circle>')
            svg.append(f'<text x="{x}" y="{y+20}" text-anchor="middle">{k+1}</text>')
        svg.append('<polyline fill="none" stroke="#5eead4" stroke-width="2" points="'+' '.join(points)+'"/>')
    svg.append('<text x="445" y="612" text-anchor="middle">Generation</text></g></svg>')
    (directory/'generations.svg').write_text('\n'.join(svg)+'\n')
