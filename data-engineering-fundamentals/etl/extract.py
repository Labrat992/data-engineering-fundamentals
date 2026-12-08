from pathlib import Path
from urllib.request import urlopen
import csv
import shutil

import polars as pl


BASE_URL = "https://d37ci6vzurychx.cloudfront.net"


def download_file(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)

    temporary = destination.with_suffix(
        destination.suffix + ".part"
    )

    try:
        with urlopen(url, timeout=120) as response:
            with temporary.open("wb") as output:
                shutil.copyfileobj(response, output)

        temporary.replace(destination)

    finally:
        temporary.unlink(missing_ok=True)


def extract_trips(
    source: Path, *, month: str, download: bool
) -> pl.DataFrame:

    if not source.is_file():

        if not download:
            raise FileNotFoundError(source)

        url = (
            f"{BASE_URL}/trip-data/"
            f"yellow_tripdata_{month}.parquet"
        )

        download_file(url, source)

    return pl.read_parquet(source)


def extract_zones(
    source: Path, *, download: bool = False
) -> list[tuple[int, str, str, str | None]]:

    if not source.is_file():

        if not download:
            raise FileNotFoundError(source)

        url = f"{BASE_URL}/misc/taxi_zone_lookup.csv"

        download_file(url, source)

    with source.open(
        encoding="utf-8-sig", newline=""
    ) as file:

        reader = csv.DictReader(file)

        return [
            (
                int(row["LocationID"]),
                row["Borough"],
                row["Zone"],
                row["service_zone"] or None,
            )
            for row in reader
        ]
