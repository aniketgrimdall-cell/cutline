import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace

import cutline
from cutline import BOOK, ROOT, FOCUS, digest, manuscript, prompt
from review import Comparison, analyze, demo_report, locate, parse, publish, validate
from studio import build_desk

SAMPLE = """## At the dock

She tucked the pearl in her sleeve.

Two boats were waiting.

## Sea fog

A vessel passed out of sight.

## Home

He recognized the pearl on sight.
"""
ROW = dict(cut=1, later=3, title="The pearl", kind="recognition",
           setup="she tucked the pearl", payoff="recognized the pearl on sight",
           loss="The recognition loses its setup.", repair="Keep the pearl.")


def sample_receipt():
    with patch.object(cutline,'subq',return_value=(json.dumps(ROW),dict(
            inputTokens=1400,outputTokens=68,model=cutline.MODEL))):
        return cutline.run(SAMPLE,'subq',[1],1)


class ManuscriptTest(unittest.TestCase):
    def test_reject_preamble_and_empty(self):
        for text in ['Preamble\n'+SAMPLE, '## A\n\n## B\n\nWords.', '## A\n\nWords.']:
            with self.assertRaises(ValueError):
                manuscript(text)

    def test_multiline(self):
        book=manuscript(SAMPLE.replace("in her", "in\r\nher"))
        self.assertEqual(len(book[0]['paragraphs']),2)
        self.assertEqual(book[0]['paragraphs'][0],'She tucked the pearl in her sleeve.')

    def test_no_truncation(self):
        b=manuscript(BOOK.read_text(encoding='utf8'))
        self.assertEqual((len(b),sum(c['words'] for c in b)),(117,459351))
        request=prompt(b,FOCUS)
        self.assertEqual(request.count('=== CHAPTER '),117)
        self.assertEqual(digest(request),'acaa8ce64f9e0878e905cfd42669855927438628b5295fdbed729fa946e6f60f')
        self.assertIn(b[-1]['paragraphs'][-1],request)
        self.assertNotIn('Two initials on a piece',request)

    def test_reject_cuts(self):
        for focus in [[],[0],[3],[1,1]]:
            with self.assertRaises(ValueError):
                prompt(manuscript(SAMPLE),focus)


class EvidenceTest(unittest.TestCase):
    def test_preserve_original(self):
        self.assertEqual(locate(manuscript(SAMPLE),1,'She TUCKED, the pearl!'),
                         {'p':1,'quote':'She tucked the pearl'})

    def test_ambiguous_or_invented(self):
        b=manuscript(SAMPLE.replace("Two boats were waiting.","She tucked the pearl away."))
        for quote in ['she tucked the pearl','she tucked a pearl','waiting','sleeve two boats were']:
            with self.assertRaises(ValueError):
                locate(b,1,quote)

    def test_cross_paragraph(self):
        with self.assertRaises(ValueError):
            locate(manuscript(SAMPLE),1,'her sleeve Two boats')

    def test_invalid_records(self):
        for change in [dict(cut=True),dict(cut=2),dict(later=1),dict(later=99),dict(setup=7),
                       dict(kind=[]),dict(other=1),dict(payoff='a false quotation goes here')]:
            with self.assertRaises(ValueError):
                validate(manuscript(SAMPLE),[1],{**ROW,**change})

    def test_parse_envelopes(self):
        for s in [json.dumps([ROW]), json.dumps(ROW), chr(96)*3+'json\n'+json.dumps(ROW)+'\n'+chr(96)*3]:
            self.assertEqual(list(parse(s)),[ROW])

    def test_exclusions_and_duplicates(self):
        r=sample_receipt()
        r['response']=r['response']+'\ninvalid\n'+r['response']
        r['responseSHA256']=digest(r['response'])
        data=analyze(SAMPLE,r)
        self.assertEqual(len(data['findings']),1)
        self.assertEqual(len(data['rejected']),2)
        self.assertNotIn('response',data['meta'])

    def test_receipt_mismatch_fails(self):
        r=sample_receipt()
        for field in ['manuscriptSHA256','promptSHA256','responseSHA256','response']:
            with self.assertRaises(ValueError):
                analyze(SAMPLE,{**r,field:'wrong'})

    def test_publication(self):
        data=analyze(SAMPLE,sample_receipt())
        with tempfile.TemporaryDirectory() as folder:
            publish(data,Path(folder),'</script>','Anon')
            script=(Path(folder)/'edition.js').read_text(encoding='utf8')
            self.assertNotIn('</script>',script)
            self.assertIn('the pearl',script)
            self.assertTrue((Path(folder)/'index.html').exists())

    def test_standalone(self):
        page=build_desk(SAMPLE,sample_receipt(),'The Pearl','Reader')
        self.assertEqual(page.count('data:image/webp;base64,'),1)
        self.assertEqual(page.count('data:image/svg+xml;base64,'),2)
        self.assertNotIn('"mark.svg"',page)
        self.assertNotIn('src="app.js"',page)
        self.assertNotIn('href="cutline.css"',page)
        self.assertIn('She tucked the pearl',page)
        self.assertIn('window.CUTLINE=',page)


class ComparisonTest(unittest.TestCase):
    def test_ranking_includes_whole_blocks(self):
        ranks=Comparison(manuscript(SAMPLE)).ranks(1)
        self.assertEqual(ranks[3,1],dict(rank=1,budget=6))
        self.assertEqual(ranks[2,1],dict(rank=2,budget=12))
        self.assertNotIn((1,1), ranks)

    def test_reference_results(self):
        cmp=Comparison(manuscript(BOOK.read_text(encoding='utf8')))
        ref=json.loads((ROOT/'data'/'reference.json').read_text(encoding='utf8'))
        self.assertEqual(len(ref),14)
        self.assertEqual(sum(cmp.ranks(c)[d,p]['budget']<=20000 for c,_,d,p,_ in ref),7)


class PublishedStudyTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = demo_report()

    def test_both_receipts_and_retrieval_counts(self):
        for report, expected in [(self.study, (611451,8,8,1)),
                                 (self.study['original'], (611079,11,1,2))]:
            rows = report['findings']
            self.assertEqual((report['meta']['inputTokens'], len(rows), len(report['rejected']),
                              sum(f['budget'] <= 20000 for f in rows)), expected)
            self.assertTrue(all(f['later']-f['cut'] >= report['meta'].get('distance', 1) for f in rows))
        refs = self.study['original']['reference']
        self.assertEqual((sum(r['pair'] for r in refs), sum(r['exact'] for r in refs)), (6,0))

    def test_featured_edit(self):
        row, = [f for f in self.study['findings'] if (f['cut'], f['later']) == (30, 111)]
        chapter = self.study['chapters'][29]
        saved = chapter['paragraphs'][row['setup']['p']-1]
        self.assertEqual((row['rank'], row['budget']), (564,157152))
        self.assertEqual((chapter['words'],len(saved.split())), (5597,41))
        self.assertIn(row['setup']['quote'], saved)

    def test_site_rebuild_matches_published_data(self):
        with tempfile.TemporaryDirectory() as path:
            publish(dict(self.study), Path(path), 'The Count of Monte Cristo', 'Alexandre Dumas')
            self.assertEqual(digest((Path(path)/'edition.js').read_text(encoding='utf8')),
                             digest((ROOT/'web'/'edition.js').read_text(encoding='utf8')))


class TransportTest(unittest.TestCase):
    def test_stream_requires_terminal_response(self):
        events = [b'event: response.created', b'data: {"type":"response.created"}', b'',
                  b'data: {"type":"response.output_text.delta","delta":"part"}']
        with self.assertRaises(RuntimeError):
            cutline.stream_response(events)
        complete=b'data: {"type":"response.completed","response":{"status":"completed"}}'
        self.assertEqual(cutline.stream_response(events+[complete])['status'],'completed')

    @patch('cutline.shutil.which',return_value='opencode')
    @patch('cutline.subprocess.run')
    def test_single_request(self, proc, _):
        def runner(parts):
            proc.return_value=SimpleNamespace(returncode=0,stdout='\n'.join(json.dumps(p) for p in parts).encode())
        output=dict(type='text',part=dict(text='ok'))
        finish=dict(type='step_finish',part=dict(reason='stop',tokens=dict(input=123,output=45,cache={'read':6})))
        runner([output,finish])
        answer,meta=cutline.opencode(SAMPLE)
        self.assertEqual(proc.call_args.kwargs['input'],SAMPLE.encode())
        self.assertEqual((answer,meta['inputTokens']),('ok',129))
        for parts in [[finish,finish],[dict(type='tool_use'),finish],
                      [dict(type='error',error=dict(message='limit'))],[]]:
            runner(parts)
            with self.assertRaises(RuntimeError):
                cutline.opencode(SAMPLE)

    @patch('cutline.urllib.request.urlopen')
    @patch.dict('os.environ',{'SUBQ_API_KEY':'test-placeholder','CUTLINE_STREAM':'0'})
    def test_subq_response(self,urlopen):
        def response(status):
            urlopen.return_value.__enter__.return_value.read.return_value=json.dumps(dict(
                status=status, model=cutline.MODEL, usage={'input_tokens':30,'output_tokens':10},
                output=[{'type':'reasoning'},{'type':'message','content':[{'type':'output_text','text':'answer'}]}]))
        response('completed')
        self.assertEqual(cutline.subq('input')[0],'answer')
        response('incomplete')
        with self.assertRaises(RuntimeError):
            cutline.subq('input')

    def test_short_input(self):
        for answer, count in [('valid',3),('',1000)]:
            with patch.object(cutline,'subq',return_value=(answer,{'inputTokens':count})):
                with self.assertRaises(RuntimeError):
                    cutline.run(SAMPLE,'subq',[1],1)


if __name__=='__main__':
    unittest.main()
