"""Fail before deployment if the generated manual or Neon navigation is broken."""
from html.parser import HTMLParser
from pathlib import Path
import sys

from check_docs import CHAPTERS, ROOT


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()
        self.links = set()

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if 'id' in attributes:
            name = attributes['id']
            if name in self.ids:
                raise ValueError(f'Duplicate HTML id {name}')
            self.ids.add(name)
        if tag == 'a' and 'href' in attributes:
            self.links.add(attributes['href'])


def verify(path):
    page = Links()
    page.feed(path.read_text(encoding='utf-8'))
    missing = ({link[1:] for link in page.links if link.startswith('#')} |
               set(CHAPTERS) | {'sources'}) - page.ids
    if missing:
        raise ValueError(f'Missing manual targets {missing}')
    for link in page.links:
        if link not in ('../', '../blog/') and not link.startswith(('#', 'https://', 'data:')):
            raise ValueError(f'Unexpected checkout-relative link {link}')
    if not {'../', '../blog/'}.issubset(page.links):
        raise ValueError('Missing navigation back to Neon or blog')
    for file in ('page.html', 'Carbon-Copy-Neon.html'):
        header = (ROOT / 'neon' / file).read_text(encoding='utf-8').split('</header>', 1)[0]
        if 'href="https://singe.github.io/RISC-Font/docs/"' not in header:
            raise ValueError(f'Docs link missing in neon/{file}')
    print(f'Validated {len(CHAPTERS)} chapters, all internal targets and Neon navigation')


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
