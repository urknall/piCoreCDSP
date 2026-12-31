import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import upstream_dashboard, upstream_removal_check, upstream_sync


class TreeCompletenessTests(unittest.TestCase):
    @patch('scripts.upstream_sync.gh_request', return_value={'truncated': True})
    def test_truncated_tree_fetches_literal_paths_directly(self, request):
        paths = ['sound/drivers/aloop.c', 'Documentation/sound/alsa-configuration.rst']
        self.assertEqual(upstream_sync.list_tree('linux/linux', 'abc123', 'token', paths), paths)

    @patch('scripts.upstream_sync.gh_request', return_value={'truncated': True})
    def test_truncated_tree_with_globs_fails_closed(self, request):
        with self.assertRaisesRegex(RuntimeError, 'glob snapshot incomplete'):
            upstream_sync.list_tree('linux/linux', 'abc123', 'token', ['sound/**/*.c'])

    @patch('scripts.upstream_sync.gh_request', return_value=None)
    def test_missing_tree_is_not_an_empty_success(self, request):
        with self.assertRaisesRegex(RuntimeError, 'no tree'):
            upstream_sync.list_tree('example/repo', 'abc123', 'token', ['one'])


class MonitoringEvidenceTests(unittest.TestCase):
    def test_pass_is_not_reported_as_workaround_validated(self):
        self.assertEqual(
            upstream_dashboard._workaround_probe_status('config_revision_cas', {'next5': {'config_revision_cas': 'PASS'}}),
            '⏳ not validated',
        )

    def test_diagnostic_pass_never_generates_removal_candidate(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            status = root / 'status.json'
            caps = root / 'caps.yml'
            probes = root / 'probes.json'
            output = root / 'candidates.json'
            status.write_text(json.dumps({'probe_results': {'diagnostic_aloop_module': 'FAIL'}}))
            caps.write_text('capabilities: []\n')
            probes.write_text(json.dumps({'branch': 'next5', 'probes': [{'capability': 'diagnostic_aloop_module', 'status': 'PASS'}]}))
            args = ['upstream_removal_check.py', '--status', str(status), '--capabilities', str(caps), '--probes', str(probes), '--output', str(output)]
            with patch('sys.argv', args), self.assertRaises(SystemExit) as result:
                upstream_removal_check.main()
            self.assertEqual(result.exception.code, 0)
            self.assertEqual(json.loads(output.read_text()), [])

class ProbeReplyTests(unittest.IsolatedAsyncioTestCase):
    async def test_v4_nested_error_is_not_treated_as_success(self):
        from probes.probe_camilla_capabilities import ws_send_recv

        class FakeWebsocket:
            async def send(self, message):
                pass

            async def recv(self):
                return json.dumps({'SetConfig': {'result': {'ConfigReadError': 'invalid'}}})

        with self.assertRaisesRegex(ValueError, 'rejected'):
            await ws_send_recv(FakeWebsocket(), 'SetConfig', 'bad yaml')

    async def test_v4_success_reply_is_accepted(self):
        from probes.probe_camilla_capabilities import ws_send_recv

        class FakeWebsocket:
            async def send(self, message):
                pass

            async def recv(self):
                return json.dumps({'GetVersion': {'result': 'Ok', 'value': '4.1.3'}})

        result = await ws_send_recv(FakeWebsocket(), 'GetVersion')
        self.assertEqual(result['GetVersion']['value'], '4.1.3')


if __name__ == '__main__':
    unittest.main()
