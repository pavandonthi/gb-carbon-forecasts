import hashlib
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from collect import collect, main, save_capture


class Response(BytesIO):
    status = 200


class CollectionTests(unittest.TestCase):
    def test_repeat_poll_keeps_both_observations(self):
        row = {"from": "2026-01-01T00:00Z", "to": "2026-01-01T00:30Z",
               "intensity": {"forecast": 0, "actual": None}}

        body = json.dumps({"data": [row]}, indent=2).encode() + b"\n"

        def fetch(url, timeout):
            self.assertTrue(url.endswith("/fw48h"))
            self.assertEqual(timeout, 30)
            return Response(body)

        with TemporaryDirectory() as tmp:
            directory = Path(tmp) / "two polls"
            with redirect_stdout(StringIO()) as output:
                main(["--output-dir", str(directory), "--count", "2"], fetch)
            first, second = map(Path, output.getvalue().splitlines())
            self.assertNotEqual(first, second)
            self.assertEqual(set(directory.iterdir()), {first, second})
            for path in (first, second):
                document = path.read_bytes()
                snapshot = json.loads(document)
                self.assertEqual(snapshot["capture_id"], path.stem)
                self.assertEqual(snapshot["http_status"], 200)
                start = datetime.fromisoformat(snapshot["requested_from"])
                end = datetime.fromisoformat(snapshot["requested_to"])
                self.assertEqual(end - start, timedelta(hours=48))
                raw = document[-1 - snapshot["response_bytes"]:-1]
                self.assertEqual(raw, body)
                self.assertEqual(snapshot["response_sha256"], hashlib.sha256(raw).hexdigest())
                self.assertEqual(snapshot["response"]["data"], [row])
                self.assertTrue(snapshot["received_at"].endswith("+00:00"))

    def test_interrupted_write_never_exposes_partial_json(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            previous = save_capture(directory, {"capture_id": "first"}, b"{}")
            original = previous.read_bytes()

            def interrupt(temp, metadata, body):
                temp.write(b'{"cap')
                temp.flush()
                self.assertEqual(list(directory.glob("*.json")), [previous])
                self.assertEqual(Path(temp.name).stat().st_size, 5)
                raise OSError("simulated write failure")

            with patch("collect.write_snapshot", side_effect=interrupt):
                with self.assertRaisesRegex(OSError, "simulated write failure"):
                    save_capture(directory, {"capture_id": "second"}, b"{}")
            self.assertEqual(list(directory.iterdir()), [previous])
            self.assertEqual(previous.read_bytes(), original)

    def test_invalid_count_stops_before_fetch(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as error:
            main(["--count", "0"], self.fail)
        self.assertEqual(error.exception.code, 2)

    def test_empty_response_leaves_no_file(self):
        with TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                collect(Path(tmp), lambda url, timeout: Response(b'{"data": []}'))
            self.assertFalse(list(Path(tmp).iterdir()))
