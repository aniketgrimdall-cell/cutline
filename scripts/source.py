"""Pin, extract and normalize a CC0 Standard Ebooks edition. No network needed for replay."""
import hashlib
import io
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

EDITION = 'alexandre-dumas_the-count-of-monte-cristo_chapman-and-hall'
COMMIT = '983d003135bd3588dda6abea03a658a0270e69d2'
URL = f'https://codeload.github.com/standardebooks/{EDITION}/zip/{COMMIT}'
TARGET = Path(__file__).resolve().parents[1] / 'data' / 'monte-cristo.md'


def clean(node):
    raw = ''.join(node.itertext()).replace('\u2060', '').replace('\u00ad', '')
    return re.sub(r'\s+', ' ', raw).strip()


def extract(archive):
    chapters = []
    with zipfile.ZipFile(archive) as z:
        for number in range(1, 118):
            path = f'{EDITION}-{COMMIT}/src/epub/text/chapter-{number}.xhtml'
            section = ET.fromstring(z.read(path)).find('.//{*}section')
            heading = clean(section.find('{*}hgroup/{*}p'))
            paras = [clean(e) for e in section if e.tag.split('}')[-1] not in ('hgroup', 'hr')]
            assert all(paras) and heading
            chapters.append('## ' + heading + '\n\n' + '\n\n'.join(paras))
    return '\n\n'.join(chapters) + '\n'


if __name__ == '__main__':
    archive = sys.argv[1] if len(sys.argv) == 2 else io.BytesIO(urllib.request.urlopen(URL, timeout=60).read())
    text = extract(archive)
    TARGET.write_bytes(text.encode())
    print(hashlib.sha256(TARGET.read_bytes()).hexdigest(), TARGET.name)
