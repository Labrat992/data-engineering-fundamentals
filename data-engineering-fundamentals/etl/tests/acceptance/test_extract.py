from io import BytesIO

import polars as pl
import pytest

import extract
from extract import extract_trips, extract_zones


def test_extract_local_parquet(tmp_path):
    path = tmp_path / "trips.parquet"

    expected = pl.DataFrame({
        "VendorID": [1, 2, 3]
    })

    expected.write_parquet(path)

    actual = extract_trips(
        path,
        month="2024-01",
        download=False,
    )

    assert actual.to_dicts() == expected.to_dicts()


def test_missing_explicit_source(tmp_path):
    with pytest.raises(FileNotFoundError):
        extract_trips(
            tmp_path / "missing.parquet",
            month="2024-01",
            download=False,
        )


def test_extract_zones(tmp_path):
    path = tmp_path / "zones.csv"

    path.write_text(
        "LocationID,Borough,Zone,service_zone\n"
        "1,Manhattan,Zone A,Yellow Zone\n"
        "2,Queens,Zone B,\n",
        encoding="utf-8",
    )

    zones = extract_zones(path)

    assert zones == [
        (1, "Manhattan", "Zone A", "Yellow Zone"),
        (2, "Queens", "Zone B", None),
    ]


def test_download_and_cache(tmp_path, monkeypatch):
    original = tmp_path / "original.parquet"

    pl.DataFrame({
        "VendorID": [1, 2]
    }).write_parquet(original)

    content = original.read_bytes()

    monkeypatch.setattr(
        extract,
        "urlopen",
        lambda *args, **kwargs: BytesIO(content),
    )

    target = tmp_path / "cache" / "trips.parquet"

    result = extract_trips(
        target,
        month="2024-01",
        download=True,
    )

    assert result.height == 2
    assert target.exists()
    assert target.read_bytes() == content
    assert not target.with_suffix(".parquet.part").exists()