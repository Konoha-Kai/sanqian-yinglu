import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from examples.minato.read_hud import BOXES, keep_mask, match, measure, runs
from examples.minato.run import HERE, build, minimax, read_json
from exchange_verdict import verdict
from review_packet import packet


class ExampleTests(unittest.TestCase):
    def test_mask(self):
        self.assertEqual(len(BOXES), 11)
        frame = np.random.default_rng(12).integers(0, 256, (1080, 1920, 3), dtype=np.uint8)
        mask = keep_mask()
        before = measure(frame)
        self.assertEqual(np.count_nonzero(mask), 32900)
        frame[mask == 0] = 0
        after = measure(frame)
        self.assertEqual(before[0], after[0])
        np.testing.assert_array_equal(before[1], after[1])

    def test_digits_do_not_count_as_casts(self):
        templates = {12: np.array([1, 0], bool), 15: np.array([0, 1], bool)}
        self.assertEqual(match(templates[15], templates), (15, 1.0))
        self.assertEqual(match(np.ones(2, bool), templates)[0], 0)
        rows = [[106, 12, .93], [106.03, 12, .99], [106.8, 15, 1], [107.45, 17, .94]]
        self.assertEqual([s['samples'] for s in runs(rows)], [2, 1, 1])
        opts, = read_json(HERE/'rounds.json')
        moves = [a for a in opts['actions'] if a['slot'] == '一技能' and
                 a['side'] == 'B' and 105.4 <= a['time'] <= 108.2]
        self.assertEqual(len(moves), 1)
        self.assertEqual(verdict({'contact': '命中', 'damage': '掉血'})['opening'], '起手待核')

    def test_minimax_uses_assumptions(self):
        spec = read_json(HERE/'choices.json')
        result = minimax(spec)
        self.assertEqual([c['floor'] for c in result['choices']], [0, -1])
        self.assertEqual(result['choices'][1]['canStopAfterReply'], 1)
        self.assertEqual(result['recommendation'], '停在散外')
        spec['choices'][1]['responses'][0]['utility'] = 1
        self.assertEqual(minimax(spec)['recommendation'], '丸子冲脸')

    def test_offline_output(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            report = build(out)
            self.assertEqual(len(report['tracks']['times']), 2745)
            self.assertEqual(len(report['events']), 16)
            self.assertEqual(len(report['trees']), 1)
            self.assertEqual(report['trees'][0]['time'], 127.371)
            self.assertNotIn('__ROUNDS__', (out/'index.html').read_text(encoding='utf-8'))
            self.assertNotIn('__STORY__', (out/'reader.html').read_text(encoding='utf-8'))
            for name in ['narration.txt', 'captions.srt', 'review-input.json']:
                self.assertEqual((out/name).read_text(encoding='utf-8'),
                                 (HERE/name).read_text(encoding='utf-8'))
            self.assertEqual(len(read_json(HERE/'story.json')), 33)
            self.assertEqual((out/'captions.srt').read_text(encoding='utf-8').count(' --> '), 113)

    def test_review_handoff_excludes_source_and_notes(self):
        data = dict(config=dict(source='private', start=0, end=9, dials={'A': {'替身': [1, 2]}}),
                    combatAnalysis=dict(actions=[dict(time=1, evidencePath='private')], damage=[]),
                    onsetAnalysis={'candidates': []}, events=[], notes='private')
        self.assertNotIn('private', json.dumps(packet(data)))


if __name__ == '__main__':
    unittest.main()
