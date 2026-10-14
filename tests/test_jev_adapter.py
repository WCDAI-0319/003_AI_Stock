"""Typed Jev contract and safe fallback using an injected HTTP transport."""
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from jev_adapter import JevAdapter

CHOICES = {'SOL_HIGH': 'normal research', 'SOL_XHIGH': 'deep interaction'}


def response():
    return {'model': 'jev-1.13.0', 'answers': {'runtime': {
        'type': 'choice', 'choice': 'SOL_HIGH', 'confidence': .8,
        'probabilities': {'SOL_HIGH': .8, 'SOL_XHIGH': .2}}},
        'usage': {'input_tokens': 100, 'output_tokens': 5}}


class JevTests(unittest.TestCase):
    def adapter(self, transport, **kwargs):
        return JevAdapter(model='jev-1.13.0', environment={'TYPESAFE_API_KEY': 'unit-test-only'},
                          transport=transport, **kwargs)

    def test_missing_credentials_never_calls_transport(self):
        called = []
        result = JevAdapter(model='jev-1.13.0', environment={},
                            transport=lambda *args: called.append(args)).choose({}, CHOICES, 'select')
        self.assertEqual(result['reason'], 'CREDENTIALS_UNAVAILABLE')
        self.assertEqual(called, [])

    def test_secondary_configured_key_cannot_enter_http_body(self):
        calls = []
        adapter = JevAdapter(model='jev-1.13.0', environment={
            'TYPESAFE_API_KEY': 'fake-primary-private', 'JEV_API_KEY': 'fake-secondary-private'},
            transport=lambda *args: calls.append(args) or response())
        with self.assertRaises(ValueError):
            adapter.choose({'objective_summary': 'fake-secondary-private'}, CHOICES, 'select')
        self.assertEqual(calls, [])

    def test_official_shape_and_key_only_in_header(self):
        seen = []
        def transport(request, timeout):
            seen.append((request, timeout))
            return response()
        result = self.adapter(transport).choose({'kind': 'research'}, CHOICES, 'select')
        request, timeout = seen[0]
        self.assertEqual(request.full_url, 'https://api.typesafe.ai/v1/systemone')
        self.assertEqual(request.get_header('Authorization'), 'Bearer unit-test-only')
        body = json.loads(request.data)
        self.assertEqual(set(body), {'model', 'state', 'questions'})
        self.assertEqual(body['questions']['runtime']['type'], 'choice')
        self.assertEqual(body['questions']['runtime']['criteria'], CHOICES)
        self.assertEqual(timeout, 15)
        self.assertNotIn('unit-test-only', request.data.decode())
        self.assertNotIn('unit-test-only', json.dumps(result))
        self.assertEqual((result['status'], result['choice']), ('success', 'SOL_HIGH'))

    def test_one_failed_request_has_safe_reason_without_retry(self):
        called = []
        def failed(*args):
            called.append(True)
            raise RuntimeError('unit-test-only private-response')
        result = self.adapter(failed).choose({}, CHOICES, 'select')
        self.assertEqual(result['status'], 'unavailable')
        self.assertEqual(len(called), 1)
        self.assertNotIn('private-response', json.dumps(result))

    def test_sensitive_or_oversized_input_is_rejected_before_call(self):
        def forbidden(*args):
            self.fail('sensitive input reached transport')
        for state in [{'api_key': 'x'}, {'nested': {'password': 'x'}},
                      {'note': 'unit-test-only'}, {'note': 'x' * 25000}]:
            with self.subTest(state_size=len(str(state))), self.assertRaises(ValueError):
                self.adapter(forbidden).choose(state, CHOICES, 'select')

    def test_malformed_answers_are_not_decisions(self):
        for delta in ['unknown_choice', 'nan', 'sum', 'bool', 'model', 'usage']:
            value = response()
            answer = value['answers']['runtime']
            if delta == 'unknown_choice': answer['choice'] = 'ASTRA_HIGH'
            if delta == 'nan': answer['confidence'] = math.nan
            if delta == 'sum': answer['probabilities']['SOL_HIGH'] = .1
            if delta == 'bool': answer['confidence'] = True
            if delta == 'model': value['model'] = 'different-model'
            if delta == 'usage': value['usage']['input_tokens'] = -1
            with self.subTest(delta=delta):
                result = self.adapter(lambda *args: value).choose({}, CHOICES, 'select')
                self.assertEqual(result['status'], 'invalid')
                self.assertNotIn('choice', result)

    def test_choice_must_have_highest_probability_and_exact_options(self):
        value = response()
        value['answers']['runtime']['choice'] = 'SOL_XHIGH'
        self.assertEqual(self.adapter(lambda *args: value).choose({}, CHOICES, 'select')['status'], 'invalid')
        value = response()
        value['answers']['runtime']['probabilities']['extra'] = 0
        self.assertEqual(self.adapter(lambda *args: value).choose({}, CHOICES, 'select')['status'], 'invalid')


if __name__ == '__main__':
    unittest.main()
