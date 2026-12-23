"""Save the national GB forecast as observed at the end of the request."""

import argparse
import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4
from urllib.request import urlopen


def write_snapshot(output, metadata, body):
    # Embed the validated UTF-8 response verbatim, including whitespace.
    output.write(json.dumps(metadata).encode("utf-8")[:-1])
    output.write(b', "response":')
    output.write(body)
    output.write(b"}")


def save_capture(directory, metadata, body):
    """Expose a complete JSON document only after closing the temporary file."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (metadata["capture_id"] + ".json")
    temp = NamedTemporaryFile(dir=directory, suffix=".tmp", delete=False)
    try:
        with temp:
            write_snapshot(temp, metadata, body)
        Path(temp.name).replace(path)
    finally:
        Path(temp.name).unlink(missing_ok=True)
    return path


def collect(directory=Path("captures"), fetch=urlopen):
    requested = datetime.now(UTC).replace(second=0, microsecond=0)
    start = requested.strftime("%Y-%m-%dT%H:%MZ")
    url = f"https://api.carbonintensity.org.uk/intensity/{start}/fw48h"
    with fetch(url, timeout=30) as response:
        status = response.status
        body = response.read()
        received = datetime.now(UTC)

    payload = json.loads(body.decode("utf-8"))
    rows = payload["data"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("No forecast intervals returned")
    for row in rows:
        if not row.get("from") or not row.get("to") or "forecast" not in row["intensity"]:
            raise ValueError("Incomplete forecast interval")

    metadata = {
        "capture_id": received.strftime("%Y%m%dT%H%M%S%fZ-") + uuid4().hex,
        "source": url,
        "requested_from": start,
        "requested_to": (requested + timedelta(hours=48)).strftime("%Y-%m-%dT%H:%MZ"),
        "received_at": received.isoformat(),
        "http_status": status,
        "response_bytes": len(body),
        "response_sha256": hashlib.sha256(body).hexdigest(),
    }
    return save_capture(directory, metadata, body)


def main(argv=None, fetch=urlopen):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("captures"),
                        help="Directory for snapshots (default: captures)")
    parser.add_argument("--count", type=int, default=1,
                        help="Number of consecutive requests (default: 1)")
    args = parser.parse_args(argv)
    if args.count < 1:
        parser.error("--count must be positive")
    for _ in range(args.count):
        print(collect(args.output_dir, fetch))


if __name__ == "__main__":
    main()
