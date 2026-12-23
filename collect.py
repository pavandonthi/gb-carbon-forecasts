"""Save the national GB forecast as observed at the end of the request."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlopen


def collect(directory=Path("captures"), fetch=urlopen):
    start = datetime.now(UTC).strftime("%Y-%m-%dT%H:%MZ")
    url = f"https://api.carbonintensity.org.uk/intensity/{start}/fw48h"
    with fetch(url, timeout=30) as response:
        body = response.read()
        received = datetime.now(UTC)

    payload = json.loads(body)
    rows = payload["data"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("No forecast intervals returned")
    for row in rows:
        if not row.get("from") or not row.get("to") or "forecast" not in row["intensity"]:
            raise ValueError("Incomplete forecast interval")

    directory.mkdir(parents=True, exist_ok=True)
    path = directory / received.strftime("%Y%m%dT%H%M%S%fZ.json")
    snapshot = {"source": url, "received_at": received.isoformat(), "response": payload}
    with path.open("x", encoding="utf-8") as output:
        json.dump(snapshot, output)
    return path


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
