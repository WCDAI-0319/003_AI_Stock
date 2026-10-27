import importlib.util
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('rights_sources', Path(__file__).resolve().parents[1] / 'tools/rights_primary_sources_20261027.py')
sources = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sources)


class SourceTests(unittest.TestCase):
    def test_redirect_handler_never_follows_an_unreviewed_location(self):
        request = sources.urllib.request.Request('https://issuer.example/dividend')
        self.assertIsNone(sources.NoRedirect().redirect_request(request, None, 307, 'Temporary Redirect',
                                                               {'Location': 'https://other.example/'}, 'https://other.example/'))

    def test_http_307_body_can_be_an_access_denial_not_a_redirect(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = {'url': 'https://issuer.example/dividend', 'primary_authority': 'issuer'}
            error = sources.urllib.error.HTTPError(source['url'], 307, 'Temporary Redirect', {},
                io.BytesIO(b'<body>FOR SECURITY REASONS, THIS PAGE CAN NOT BE ACCESSED.</body>'))
            with patch.object(sources, 'CACHE', Path(tmp)), patch.object(sources, 'ROOT', Path(tmp)), patch.object(sources, 'open_once', side_effect=error):
                result = sources.fetch(source)
                self.assertEqual(result['status'], 'ACCESS_RESTRICTED_DO_NOT_RETRY')
                self.assertEqual(result['http_status'], 307)
                self.assertTrue(result['sha256'])

    def test_embedded_recaptcha_script_is_not_a_visible_access_denial(self):
        html = '<script src="recaptcha.js">captcha</script><table><tr><th>支付日</th><td>2025/08/07</td></tr></table>'
        result = sources.extract_html(html)
        self.assertFalse(result['access_restricted'])
        self.assertEqual(result['rows'][0][1]['text'], '2025/08/07')

    def test_visible_security_denial_is_not_a_rights_source(self):
        result = sources.extract_html('<body>FOR SECURITY REASONS, THIS PAGE CAN NOT BE ACCESSED.</body>')
        self.assertTrue(result['access_restricted'])

    def test_cached_receipt_cannot_silently_accept_changed_source_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = {'url': 'https://issuer.example/dividend', 'primary_authority': 'issuer'}
            stem = Path(tmp) / sources.sha(source['url'].encode())[:24]
            stem.with_suffix('.body').write_bytes(b'changed')
            stem.with_suffix('.receipt.json').write_text(json.dumps({'status': 'RETRIEVED', 'sha256': sources.sha(b'original')}))
            with patch.object(sources, 'CACHE', Path(tmp)), patch.object(sources, 'open_once') as network:
                with self.assertRaisesRegex(ValueError, 'CACHED_SOURCE_CHANGED'):
                    sources.fetch(source)
                network.assert_not_called()


if __name__ == '__main__':
    unittest.main()
