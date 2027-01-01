"""Build an offline reader with the cited source files. Requires Pandoc 3."""
import base64
import html
import re
import subprocess
import argparse
from pathlib import Path
from check_docs import DOCS, ROOT, check, chapters

STYLE = """
:root{color-scheme:light dark;--bg:#f6f8f7;--fg:#162732;--accent:#026861;--line:#cededa;--soft:#e7eeed;--muted:#48606a}
@media(prefers-color-scheme:dark){:root{--bg:#0d151e;--fg:#dde9ef;--line:#304654;--soft:#172734;--accent:#69e4cd;--muted:#a5bac9}}
*{box-sizing:border-box}
html{scroll-padding-top:1rem}body{margin:auto;max-width:1220px;background:var(--bg);color:var(--fg);font:17px/1.65 system-ui,sans-serif}
nav{position:fixed;top:0;width:270px;height:100vh;padding:28px 16px;overflow:auto;background:#102333;color:#edf6fa;font-size:14px}
nav a{display:block;padding:5px 8px;color:inherit;text-decoration:none;border-radius:4px}
nav a:hover,nav a:focus{background:#214054;color:#80ffdc}
nav span{color:#76dac8;font:12px monospace;margin-right:.8em}
nav strong{display:block;font-size:22px;padding:0 8px}
nav small{display:block;padding:0 8px 18px;color:#bdd1da}
main{margin-left:270px;padding:0 5%;overflow-wrap:anywhere}
section{border-bottom:1px solid var(--line);padding:3rem 0}
h1,h2,h3{line-height:1.2;letter-spacing:-.025em}h1{font-size:clamp(2rem,4vw,3rem);margin:.4em 0}
h2{margin-top:1.6em;font-size:1.48em}h3{margin-top:1.6em}p,li{max-width:74ch}
li{margin:.45em 0}a{color:var(--accent);text-underline-offset:.18em;text-decoration-thickness:1px}
header,footer{font:600 .8rem ui-monospace,monospace;color:var(--muted);letter-spacing:.06em}
footer{margin-top:2.2rem}code,pre{font: .9em/1.55 ui-monospace,monospace;background:var(--soft);border-radius:4px}
code{padding:.12em .22em}pre{padding:1em;overflow:auto;border-left:3px solid var(--accent)}
pre code{font:inherit;padding:0}img{width:100%;height:auto;border-radius:8px}
table{border-collapse:collapse;font-size:.9em;width:100%}th,td{text-align:left;padding:.65em;vertical-align:top;border-bottom:1px solid var(--line)}
th{background:var(--soft)}td:first-child{font-weight:550}td code{font-size:.94em}
.scroll{overflow-x:auto}summary{cursor:pointer;padding:.35em;color:var(--accent)}details pre{max-height:72vh}
:target{outline-offset:2px}details:has(:target) summary{background:var(--soft)}
@media(max-width:850px){nav{position:relative;width:auto;height:auto;columns:2;column-gap:8px;padding:16px 10px}nav a{break-inside:avoid}main{margin:0}body{font-size:16px}table{min-width:550px}section{padding:2rem 0}}
@media print{nav,details,footer,#sources{display:none}main{margin:0;padding:0}section{break-before:page;padding-top:0}body{font-size:10pt}pre{white-space:pre-wrap}tr,h2,h3{break-inside:avoid}table{min-width:0}h2,h3{break-after:avoid}}
"""


def build(target, pages_ref=None):
    check()
    pages = chapters()
    sources = {}
    nav, content = [], []

    home = '<a href="../">← Neon demo</a><a href="../blog/">Research blog</a>' if pages_ref else ''

    def link(match):
        dest = match.group(1)
        if dest.startswith('https://'):
            return match.group()
        path = (DOCS / dest).resolve()
        if path.parent == DOCS and path.stem in pages and path.suffix == '.md':
            return f'href="#{path.stem}"'
        if path.is_dir() or path.suffix in {'.ttf', '.wasm', '.html'}:
            label = html.escape(str(path.relative_to(ROOT)))
            if pages_ref:
                if label == 'neon/Carbon-Copy-Neon.html':
                    dest = '../'
                elif label == 'blog':
                    dest = '../blog/'
                elif path.is_dir():
                    dest = f'https://github.com/singe/RISC-Font/tree/{pages_ref}/{label}'
                else:
                    dest = f'https://raw.githubusercontent.com/singe/RISC-Font/{pages_ref}/{label}'
            return f'href="{dest}" title="{label}"'
        if path.suffix == '.txt':
            data = base64.b64encode(path.read_bytes()).decode()
            return f'download="{path.name}" href="data:text/plain;base64,{data}"'
        key = sources.setdefault(path, f'file{len(sources)}')
        return f'href="#{key}" title="{path.relative_to(ROOT)}"'

    def figure(match):
        data = base64.b64encode((DOCS / match.group(1)).read_bytes()).decode()
        return f'src="data:image/svg+xml;base64,{data}"'

    for i, (name, md) in enumerate(pages.items()):
        title = html.escape(md.splitlines()[0][2:])
        nav.append(f'<a href="#{name}"><span>{i:02}</span>{title}</a>')
        body = subprocess.run(['pandoc', '-f', 'gfm', '-t', 'html5', '--wrap=none',
                               '--no-highlight'], input=md, text=True, check=True,
                              capture_output=True).stdout
        body = re.sub(r'href="([^"]+)"', link, body)
        body = re.sub(r'src="([^"]+)"', figure, body)
        body = body.replace(' id="', f' id="{name}-')
        body = body.replace('<table>', '<div class="scroll"><table>').replace('</table>', '</table></div>')
        if not i and pages_ref:
            body += (f'<p>Built from <a href="https://github.com/singe/RISC-Font/tree/{pages_ref}/docs">'
                     f'Git revision {pages_ref[:8]}</a>. Use Find to search the manual. '
                     'Code links open the source appendix. Use Back to return.</p>')
        elif not i:
            body += ('<p><strong>Offline reader.</strong> Use Find to search the manual. '
                     'Code links open the embedded source appendix. Use Back to return. '
                     'For directory, font, WASM and demo links, open this reader inside '
                     'the docs folder of the companion archive or checkout.</p>')
        content.append(f'<section id="{name}"><header>RISC FONT &nbsp; / &nbsp; {i:02}</header>{body}'
                       '<footer><a href="#contents">CONTENTS ↑</a></footer></section>')
    appendix = []
    for path, key in sorted(sources.items()):
        appendix.append(f'<details><summary>{html.escape(str(path.relative_to(ROOT)))}</summary>'
                        f'<div id="{key}"><pre>{html.escape(path.read_text())}</pre></div></details>')
    target.write_text(f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>RISC Font • System manual</title><style>{STYLE}</style>
<nav id="contents"><strong>RISC Font</strong><small>v1.48.1 · Awaiting Input</small>{home}{''.join(nav)}
<a href="#sources"><span>+</span>Source appendix</a></nav>
<main>{''.join(content)}<section id="sources"><h1>Source appendix</h1>
<p>Source files from the documented revision. Expand any file to read it or search within it.</p>
{''.join(appendix)}</section></main></html>""", encoding='utf8')
    print(f'{target} includes {len(sources)} source files')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path)
    parser.add_argument('--pages-ref', help='Full Git SHA for the GitHub Pages edition')
    args = parser.parse_args()
    if args.pages_ref is not None and not re.fullmatch('[0-9a-f]{40}', args.pages_ref):
        parser.error('Expected a full Git SHA')
    build(args.target, args.pages_ref)
