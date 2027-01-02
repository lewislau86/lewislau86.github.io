"""Rebuild the fixed ETH/USDT and BTC/USDT spot teaching dataset from public daily archives."""

import argparse
import calendar
import csv
import hashlib
import io
import json
import subprocess
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "skills/nautilus-lab/assets"
BASE = "https://data.binance.vision/data/spot/monthly/klines/{symbol}/1d/"
CACHE = ROOT / ".cache/quant/history"


def monthly(symbol, key):
    name = f"{symbol}-1d-{key}.zip"
    for f in [name, name + ".CHECKSUM"]:
        target = CACHE / f
        if not target.exists() or not target.stat().st_size:
            raw = subprocess.check_output(
                [
                    "curl",
                    "-fsS",
                    "--retry",
                    "3",
                    "--retry-all-errors",
                    "--max-time",
                    "40",
                    BASE.format(symbol=symbol) + f,
                ]
            )
            if not raw:
                raise ValueError("Empty archive response: " + f)
            target.write_bytes(raw)
    raw = (CACHE / name).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if (CACHE / (name + ".CHECKSUM")).read_text().split() != [digest, name]:
        raise ValueError("Archive checksum mismatch: " + key)
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        csv_text = archive.read(name[:-4] + ".csv").decode("ascii")
    records = []
    for row in csv.reader(io.StringIO(csv_text)):
        # Spot archives switched from milliseconds to microseconds on 2025-01-01.
        unit = 1000000 if key >= "2025-01" else 1000
        stamp = date.fromisoformat(f"{key}-{len(records) + 1:02}")
        if int(row[0]) != (stamp - date(1970, 1, 1)).days * 86400 * unit:
            raise ValueError("Missing or reordered UTC candle: " + str(stamp))
        prices = [Decimal(p) * 100 for p in row[1:5]]
        if not all(p == int(p) and p > 0 for p in prices):
            raise ValueError("Off tick: " + str(stamp))
        records.append([str(stamp), *map(int, prices)])
    if len(records) != calendar.monthrange(stamp.year, stamp.month)[1]:
        raise ValueError("Incomplete month: " + key)
    return name, digest, records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    for symbol in ("ETHUSDT", "BTCUSDT"):
        OUT = ASSETS / (symbol[:3].lower() + "-usdt.json")
        data = {
            "source": BASE.format(symbol=symbol),
            "symbol": symbol,
            "interval": "1d",
            "timezone": "UTC",
            "sha256": {},
            "rows": [],
        }
        with ThreadPoolExecutor(max_workers=3) as pool:
            for name, digest, rows in pool.map(
                lambda month, symbol=symbol: monthly(symbol, month),
                (f"{y}-{m:02}" for y in range(2023, 2026) for m in range(1, 13)),
            ):
                data["sha256"][name] = digest
                data["rows"].extend(rows)
        body = json.dumps(data, separators=(",", ":")) + "\n"
        if args.check:
            if OUT.read_text() != body:
                raise SystemExit("History differs from source")
        else:
            OUT.write_text(body)
        print(
            len(data["sha256"]),
            "archives,",
            len(data["rows"]),
            "bars",
            data["rows"][0],
            data["rows"][-1],
        )
