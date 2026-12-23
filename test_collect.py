import json
import unittest
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from collect import collect, main
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO


class CollectionTests(unittest.TestCase):
    def test_repeat_poll_keeps_both_observations(self):
        row = {"from": "2026-01-01T00:00Z", "to": "2026-01-01T00:30Z",
               "intensity": {"forecast": 0, "actual": None}}

        def fetch(url, timeout):
            self.assertTrue(url.endswith("/fw48h"))
            self.assertEqual(timeout, 30)
            return BytesIO(json.dumps({"data": [row]}).encode())

        with TemporaryDirectory() as tmp:
            directory = Path(tmp) / "two polls"
            with redirect_stdout(StringIO()) as output:
                main(["--output-dir", str(directory), "--count", "2"], fetch)
            first, second = map(Path, output.getvalue().splitlines())
            self.assertNotEqual(first, second)
            self.assertEqual(set(directory.iterdir()), {first, second})
            for path in (first, second):
                snapshot = json.loads(path.read_text())
                self.assertEqual(snapshot["response"]["data"], [row])
                self.assertTrue(snapshot["received_at"].endswith("+00:00"))

    def test_invalid_count_stops_before_fetch(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
            main(["--count", "0"], self.fail)
        self.assertEqual(error.exception.code, 2)

    def test_empty_response_leaves_no_file(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                collect(Path(tmp), lambda url, timeout: BytesIO(b'{"data": []}'))
            self.assertFalse(list(Path(tmp).iterdir()))
