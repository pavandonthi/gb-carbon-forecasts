import json
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from collect import collect


class CollectionTests(unittest.TestCase):
    def test_repeat_poll_keeps_both_observations(self):
        row = {"from": "2026-01-01T00:00Z", "to": "2026-01-01T00:30Z",
               "intensity": {"forecast": 0, "actual": None}}

        def fetch(url, timeout):
            self.assertTrue(url.endswith("/fw48h"))
            return BytesIO(json.dumps({"data": [row]}).encode())

        with TemporaryDirectory() as tmp:
            first = collect(Path(tmp), fetch)
            second = collect(Path(tmp), fetch)
            self.assertNotEqual(first, second)
            self.assertEqual(json.loads(first.read_text())["response"]["data"], [row])

    def test_empty_response_leaves_no_file(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                collect(Path(tmp), lambda url, timeout: BytesIO(b'{"data": []}'))
            self.assertFalse(list(Path(tmp).iterdir()))
