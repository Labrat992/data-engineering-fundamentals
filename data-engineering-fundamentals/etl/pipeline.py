import argparse
import os
import sys
from datetime import date
from pathlib import Path

import psycopg

from extract import extract_trips
from load import load_trips
from transform import clean_trips

DEFAULT_MONTH = "2024-01"
DEFAULT_DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def parse_month(value: str) -> str:
    try:
        date.fromisoformat(f"{value}-01")
    except ValueError:
        raise argparse.ArgumentTypeError("month must be in YYYY-MM format") from None
    return value


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Append a month of Yellow Taxi trips.")
    parser.add_argument("--month", type=parse_month, default=DEFAULT_MONTH)
    parser.add_argument(
        "--data-dir", type=Path, default=os.environ.get("TAXI_DATA_DIR") or DEFAULT_DATA_DIR,
        help="absolute data directory (overrides TAXI_DATA_DIR)",
    )
    parser.add_argument("--source", type=Path, help="use a local Parquet file without downloading")

    args = parser.parse_args(argv)
    if not args.data_dir.is_absolute():
        parser.error("the data directory must be an absolute path")
    args.download = args.source is None
    if args.download:
        args.source = args.data_dir / "raw" / "yellow_taxi" / f"yellow_tripdata_{args.month}.parquet"
    else:
        args.source = args.source.resolve()
    return args


def run(args: argparse.Namespace) -> None:
    source = extract_trips(args.source, month=args.month, download=args.download)
    trips = clean_trips(source)
    with psycopg.connect(connect_timeout=10) as conn:
        load_trips(conn, trips)
    # TODO: Report source, accepted and loaded counts and elapsed time.


def main() -> int:
    try:
        run(parse_args())
    except NotImplementedError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
