"""Check consequential scoring errors without downloading or running Qwen."""
import copy
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import part_a as a


class ScoringChecks(unittest.TestCase):
    def setUp(self):
        self.gold = {'gold_id': 'g1', 'name': 'unity_gain_bandwidth', 'value': 192,
                     'unit': 'kHz', 'role': 'reported_measurement', 'operator': '=',
                     'acceptable_pages': [3, 4], 'condition_patterns': ['1\\s*nf']}
        self.pred = {'id': 'f1', 'category': 'reported_results', 'name': 'unity_gain_bandwidth',
                     'value': 0.192, 'unit': 'MHz', 'operator': '=', 'role': 'reported_measurement',
                     'conditions': 'CL = 1 nF', 'status': 'supported',
                     'evidence': [{'source_id': 'p3_text', 'page': 3, 'quote': '192 kHz'}]}

    def test_same_quantity_in_different_units(self):
        self.assertTrue(a.match_fact(self.pred, self.gold)[0])
        p = copy.deepcopy(self.pred)
        p['unit'] = 'GHz'
        self.assertFalse(a.match_fact(p, self.gold)[0])

    def test_measurement_cannot_become_requirement(self):
        p = copy.deepcopy(self.pred)
        p['role'] = 'design_requirement'
        self.assertEqual(a.match_fact(p, self.gold), (False, 'role'))

    def test_condition_and_page_are_required(self):
        p = copy.deepcopy(self.pred)
        p['conditions'] = 'CL = 10 pF'
        self.assertEqual(a.match_fact(p, self.gold), (False, 'conditions'))
        p = copy.deepcopy(self.pred)
        p['evidence'][0]['page'] = 1
        self.assertEqual(a.match_fact(p, self.gold), (False, 'evidence_page'))

    def test_duplicate_predictions_do_not_inflate_recall(self):
        matching = a.maximum_matching([self.pred, copy.deepcopy(self.pred)], [self.gold])
        self.assertEqual(len(matching), 1)
        scores = a.metrics(len(matching), 2 - len(matching), 1 - len(matching))
        self.assertEqual(scores['precision'], 0.5)
        self.assertEqual(scores['recall'], 1.0)
        self.assertAlmostEqual(scores['f1'], 2/3)

    def test_reviewed_equivalent_condition_still_gets_one_to_one_credit(self):
        p = copy.deepcopy(self.pred)
        p['conditions'] = 'CL = 1000 pF'
        self.assertFalse(a.match_fact(p, self.gold)[0])
        # A human can establish that 1000 pF and 1 nF are equivalent.
        matching = a.maximum_matching([p, copy.deepcopy(p)], [self.gold], [(0, 0), (1, 0)])
        self.assertEqual(len(matching), 1)

    def test_frozen_references_cannot_be_silently_replaced(self):
        with tempfile.TemporaryDirectory() as temporary, patch.object(a, 'ROOT', Path(temporary)):
            a.save_json(a.ROOT/'data/manifest.json', {'papers': [{'paper_id':'case','split':'test'}]})
            a.save_json(a.ROOT/'data/gold/case.json', {'facts': [self.gold]})
            original = a.freeze_protocol('test reviewer')
            self.assertEqual(a.freeze_protocol('test reviewer')['frozen_at'], original['frozen_at'])
            a.save_json(a.ROOT/'data/gold/case.json', {'facts': []})
            with self.assertRaises(RuntimeError): a.check_frozen()
            with self.assertRaises(RuntimeError): a.freeze_protocol('test reviewer')

    def test_invalid_unit_does_not_match_or_crash(self):
        p = copy.deepcopy(self.pred)
        p['unit'] = 'not_a_real_unit'
        self.assertFalse(a.match_fact(p, self.gold)[0])

    def test_percent_and_fraction_equivalence(self):
        self.assertEqual(a.numeric_base(21, '%'), a.numeric_base(0.21, '1'))
        self.assertNotEqual(a.numeric_base(21, 'dB'), a.numeric_base(21, '1'))

    def test_missing_brace_is_not_silently_repaired(self):
        with self.assertRaises(ValueError):
            a.parse_model_json('{"facts": []')
        self.assertEqual(a.parse_model_json('```json\n{"facts": []}\n```'), {'facts': []})

    def test_citation_anchor_checks_do_not_claim_semantic_support(self):
        pack = {'paper_id': 'example', 'sources': [{'source_id': 'p3_text', 'page': 3,
                'text': 'The gain-bandwidth product is 192 kHz.', 'image_path': None}]}
        task = {'schema_version': '1.0', 'circuit_id': 'example', 'facts': [self.pred], 'missing_inputs': []}
        checked = a.validate_task(task, pack)
        self.assertTrue(checked['schema_valid'])
        self.assertEqual(checked['citation_checks'][0]['check'], 'quote_found')
        p = copy.deepcopy(task)
        p['facts'][0]['evidence'][0]['quote'] = 'An invented result of 400 kHz'
        self.assertEqual(a.validate_task(p, pack)['citation_checks'][0]['check'], 'quote_not_found')


if __name__ == '__main__':
    unittest.main(verbosity=2)
