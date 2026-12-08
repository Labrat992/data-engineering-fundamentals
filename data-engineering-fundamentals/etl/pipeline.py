import argparse
import os
import sys
from datetime import date
from pathlib import Path
from time import perf_counter

import psycopg

from extract import extract_trips, extract_zones
from transform import clean_trips
from load import load_trips, load_zones


DEFAULT_MONTH = "2024-01"
DEFAULT_DATA_DIR = (
    Path(__file__).resolve().parent.parent / "data"
)


def parse_month(value: str) -> str:
    try:
        date.fromisoformat(f"{value}-01")
    except ValueError:
        raise argparse.ArgumentTypeError(
            "month must be in YYYY-MM format"
        ) from None

    return value


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="NYC Yellow Taxi ETL pipeline"
    )

    parser.add_argument(
        "--month",
        type=parse_month,
        default=DEFAULT_MONTH,
    )

    parser.add_argument(
        "--data-dir",
        type=Path,
        default=os.environ.get("TAXI_DATA_DIR")
        or DEFAULT_DATA_DIR,
    )

    parser.add_argument(
        "--source",
        type=Path,
        help="Use a local Parquet file",
    )

    parser.add_argument(
        "--zones-only",
        action="store_true",
        help="Load only taxi zone reference data",
    )

    args = parser.parse_args(argv)

    if not args.data_dir.is_absolute():
        parser.error(
            "the data directory must be an absolute path"
        )

    if args.zones_only and args.source is not None:
        parser.error(
            "--source cannot be used with --zones-only"
        )

    args.download = args.source is None

    if args.download:
        args.source = (
            args.data_dir
            / "raw"
            / "yellow_taxi"
            / f"yellow_tripdata_{args.month}.parquet"
        )
    else:
        args.source = args.source.resolve()

    return args


def run(args):
    start = perf_counter()

    if args.zones_only:

        zone_path = (
            args.data_dir
            / "raw"
            / "reference"
            / "taxi_zone_lookup.csv"
        )

        zones = extract_zones(
            zone_path,
            download=True,
        )

        with psycopg.connect(
            connect_timeout=10
        ) as conn:

            inserted = load_zones(conn, zones)

        print(f"Source zones: {len(zones):,}")
        print(f"Accepted zones: {len(zones):,}")
        print(f"Inserted zones: {inserted:,}")

    else:

        source = extract_trips(
            args.source,
            month=args.month,
            download=args.download,
        )

        trips = clean_trips(source)

        with psycopg.connect(
            connect_timeout=10
        ) as conn:

            inserted = load_trips(conn, trips)

        print(f"Source trips: {source.height:,}")
        print(f"Accepted trips: {trips.height:,}")
        print(
            f"Rejected trips: "
            f"{source.height - trips.height:,}"
        )
        print(f"Inserted trips: {inserted:,}")

    elapsed = perf_counter() - start
    print(f"Elapsed seconds: {elapsed:.2f}")


def main():
    try:
        run(parse_args())

    except (OSError, psycopg.Error, ValueError) as error:
        print(f"Pipeline error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())