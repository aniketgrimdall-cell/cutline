"""Validate anchors, compare retrieval coverage, and build a portable Cutline desk."""
import argparse
from collections import Counter
from functools import lru_cache
import json
import math
from pathlib import Path
import re
from cutline import ROOT, BOOK, digest, manuscript, prompt

FIELDS = {'cut', 'later', 'title', 'kind', 'setup', 'payoff', 'loss', 'repair'}
KINDS = {'cause', 'recognition', 'echo'}


def tokens(s):
    return [x for x in re.findall(r'[^\W_]+', s.casefold()) if len(x) >= 3]


def windows(book, width=220):
    """Contiguous blocks of roughly 220 words, never breaking a paragraph."""
    for c, ch in enumerate(book, 1):
        block, words, start = [], 0, 1
        for p, para in enumerate(ch['paragraphs'], 1):
            block.append(para)
            words += len(para.split())
            if words >= width or p == len(ch['paragraphs']):
                yield c, start, p, words, Counter(tokens(' '.join(block)))
                start, block, words = p + 1, [], 0


class Comparison:
    """BM25 ranked by all nontrivial terms in the cut chapter. No answer leakage."""
    def __init__(self, book):
        self.book = book
        self.blocks = list(windows(book))

    @lru_cache(maxsize=64)
    def ranks(self, cut):
        query = Counter(tokens(' '.join(self.book[cut-1]['paragraphs'])))
        pool = [w for w in self.blocks if w[0] > cut]
        df = Counter(t for *_, freq in pool for t in freq)
        mean = sum(sum(w[-1].values()) for w in pool) / max(1, len(pool)) or 1
        idf = {t: math.log(1 + (len(pool) - df[t] + .5)/(df[t]+.5)) for t in query}

        def score(w):
            freq = w[-1]
            norm = 1.2 * (.25 + .75 * sum(freq.values()) / mean)
            return sum(idf[t] * (1+math.log(query[t])) * 2.2*n/(n+norm)
                       for t,n in freq.items() if t in query)

        used, lookup = 0, {}
        for rank, (c, start, end, size, _) in enumerate(sorted(pool, key=score, reverse=True), 1):
            used += size
            for p in range(start, end+1):
                lookup[c, p] = {'rank': rank, 'budget': used}
        return lookup


def locate(book, number, text):
    """Match a single consecutive sequence, allowing typography changes only."""
    if type(number) is not int or not 1 <= number <= len(book):
        raise ValueError('unknown chapter')
    if not isinstance(text, str) or len(text) > 500:
        raise ValueError('invalid quote')
    pattern = re.findall(r'[^\W_]+', text.lower())
    if len(pattern) < 4:
        raise ValueError('short quote')
    matches = []
    for p, paragraph in enumerate(book[number-1]['paragraphs'], 1):
        words = list(re.finditer(r'[^\W_]+', paragraph))
        keys = [word.group().lower() for word in words]
        for i, key in enumerate(keys):
            if key == pattern[0] and keys[i:i+len(pattern)] == pattern:
                start = words[i].start()
                end = words[i+len(pattern)-1].end()
                matches.append({'p': p, 'quote':paragraph[start:end]})
    if len(matches) != 1:
        raise ValueError(f'chapter {number}: {len(matches)} matching anchors')
    return matches[0]


def validate(book, focus, obj):
    if not isinstance(obj, dict) or set(obj) != FIELDS:
        raise ValueError('unexpected fields')
    c, later = obj['cut'], obj['later']
    if type(c) is not int or type(later) is not int or c not in focus or not c < later <= len(book):
        raise ValueError('invalid direction or chapter')
    for field in FIELDS - {'cut', 'later'}:
        if not isinstance(obj[field], str) or not 0 < len(obj[field].strip()) <= 700:
            raise ValueError(f'invalid {field}')
    if obj['kind'] not in KINDS:
        raise ValueError('invalid kind')
    return {**obj, 'setup': locate(book, c, obj['setup']), 'payoff': locate(book, later, obj['payoff'])}


def parse(answer):
    answer = re.sub(r'(?m)^' + chr(96)*3 + r'\w*\s*$', '', answer).strip()
    try:
        parsed = json.loads(answer)
    except json.JSONDecodeError:
        for line in answer.splitlines():
            if line.strip():
                try:
                    yield json.loads(line.strip().rstrip(','))
                except json.JSONDecodeError:
                    yield None
    else:
        yield from (parsed if isinstance(parsed, list) else [parsed])


def analyze(text, receipt, reference=()):
    book = manuscript(text)
    focus = receipt['focus']
    distance = receipt.get('distance',1)
    request = prompt(book, focus, receipt['count'],distance)
    for key, value in [('manuscript',text), ('prompt',request), ('response',receipt['response'])]:
        if digest(value) != receipt[key+'SHA256']:
            raise ValueError(f'{key} hash mismatch')
    comparison = Comparison(book)
    good, rejects, seen = [], [], set()
    for i, obj in enumerate(parse(receipt['response']), 1):
        try:
            row = validate(book, focus, obj)
            c, d, a, b = row['cut'], row['later'], row['setup']['p'], row['payoff']['p']
            if d-c < distance:
                raise ValueError('shorter than minimum chapter gap')
            if (c,d,a,b) in seen:
                raise ValueError('duplicate evidence')
            seen.add((c,d,a,b))
            row.update(comparison.ranks(c)[d,b])
            row['id'] = i
            good.append(row)
        except ValueError as exc:
            rejects.append({'id':i,'reason':str(exc)})
    refs = []
    for c, a, d, b, note in reference:
        if c not in focus:
            continue
        if not (1 <= a <= len(book[c-1]['paragraphs']) and 1 <= b <= len(book[d-1]['paragraphs'])):
            raise ValueError('bad reference')
        refs.append(dict(cut=c, setup=a, later=d, payoff=b, note=note,
                         pair=any((c,d) == item[:2] for item in seen),
                         exact=(c,d,a,b) in seen, **comparison.ranks(c)[d,b]))
    return dict(meta={k:v for k,v in receipt.items() if k!='response'}, chapters=book,
                findings=good, rejected=rejects, reference=refs)


def demo_report():
    """Two independently replayable prompts. Only the normalized manuscript is shared."""
    text = BOOK.read_text(encoding='utf8')
    def load(filename):
        return json.loads((ROOT / filename).read_text(encoding='utf8'))
    original = analyze(text,load('runs/savant.json'),load('data/reference.json'))
    distant = analyze(text,load('runs/distance.json'))
    checks = load('data/readings.json')
    for report, name in [(original,'original'), (distant,'distance')]:
        notes = checks[name]
        if report['meta']['responseSHA256'] != notes['responseSHA256']:
            raise ValueError('Editorial checks refer to a different model output')
        for f in report['findings']:
            if str(f['id']) in notes:
                f['check'] = notes[str(f['id'])]
        print(name, len(report['findings']), 'links,',len(report['rejected']), 'excluded,',
              sum(f['budget']>20000 for f in report['findings']), 'outside 20k retrieval')
    del original['chapters']
    distant['original'] = original
    return distant


def publish(report, out, title, author):
    if not report['findings']:
        raise ValueError('No findings passed. Inspect your receipt.')
    report.update(title=title, author=author)
    out.mkdir(exist_ok=True, parents=True)
    payload = json.dumps(report, ensure_ascii=False, separators=(',', ':')).replace('<',r'\u003c')
    (out / 'edition.js').write_bytes(('window.CUTLINE='+payload+';\n').encode())
    for asset in ['index.html', 'cutline.css', 'app.js', 'harbour.webp','mark.svg']:
        source = ROOT / 'web' / asset
        if source.resolve() != (out / asset).resolve():
            (out / asset).write_bytes(source.read_bytes())


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--book', type=Path, default=BOOK)
    parser.add_argument('--run', type=Path, default=ROOT/'runs'/'savant.json')
    parser.add_argument('--out', type=Path, default=ROOT/'preview')
    parser.add_argument('--title')
    parser.add_argument('--author')
    parser.add_argument('--demo', action='store_true', help='Rebuild both included Monte Cristo studies offline.')
    args = parser.parse_args()
    demo = args.book.resolve()==BOOK.resolve()
    reference = json.loads((ROOT/'data'/'reference.json').read_text(encoding='utf8')) if demo else []
    if args.demo and not demo:
        parser.error('--demo is only for the included book.')
    result = demo_report() if args.demo else analyze(args.book.read_text(encoding='utf8'),json.loads(args.run.read_text(encoding='utf8')),reference)
    print(len(result['findings']), 'anchored links.',len(result['rejected']),'excluded.', result['rejected'])
    for w in (5000,20000,50000):
        print(w, 'retrieved words:', sum(f['budget']<=w for f in result['findings']), 'model anchors,',
              sum(f['budget']<=w for f in result['reference']), 'reference anchors')
    print('Chapter pairs in common:',sum(r['pair'] for r in result['reference']))
    publish(result, args.out, args.title or ('The Count of Monte Cristo' if demo else args.book.stem),
            args.author if args.author is not None else ('Alexandre Dumas' if demo else 'Private edition'))
    print(args.out / 'index.html')
