from datetime import datetime

import polars as pl
import psycopg
import pytest

from extract import extract_trips
from transform import clean_trips
from load import load_trips, load_zones


@pytest.fixture
def tiny_file(tmp_path):
    start = datetime(2024, 1, 2, 12, 0)
    end = datetime(2024, 1, 2, 12, 15)

    source = pl.DataFrame({
        "VendorID": [1, 2, 1],
        "tpep_pickup_datetime": [start] * 3,
        "tpep_dropoff_datetime": [end] * 3,
        "passenger_count": [1, None, 1],
        "trip_distance": [2.5, 0.0, -1.0],
        "PULocationID": [1, 999, 1],
        "DOLocationID": [2, 1, 2],
        "payment_type": [1, 1, 1],
        "fare_amount": [10.0, -1.23, 5.0],
        "tip_amount": [2.0, None, 0.0],
        "total_amount": [12.0, -1.23, 5.0],
    })

    path = tmp_path / "fixture.parquet"
    source.write_parquet(path)

    return path


def trip_count(conn):
    return conn.execute(
        "SELECT COUNT(*) FROM raw.yellow_taxi_trips"
    ).fetchone()[0]


def test_trip_append_and_copy_rollback(tiny_file):

    with psycopg.connect(
        connect_timeout=5,
        autocommit=True,
    ) as conn:

        assert conn.execute(
            "SELECT current_database()"
        ).fetchone()[0] == "nibm_l02_fixture"

        initial = trip_count(conn)

        with conn.transaction(force_rollback=True):

            source = extract_trips(
                tiny_file,
                month="2024-01",
                download=False,
            )

            trips = clean_trips(source)

            assert source.height == 3
            assert trips.height == 2

            # First load
            assert load_trips(conn, trips) == 2
            assert trip_count(conn) == initial + 2

            # Load the same file again
            repeated = clean_trips(
                extract_trips(
                    tiny_file,
                    month="2024-01",
                    download=False,
                )
            )

            assert load_trips(conn, repeated) == 2
            assert trip_count(conn) == initial + 4

            before_failure = trip_count(conn)

            # Introduce a NOT NULL violation
            invalid = trips.with_columns(
                pl.lit(
                    None,
                    dtype=pl.Datetime("us"),
                ).alias("pickup_datetime")
            )

            batch = pl.concat([trips, invalid])

            # Verify that a failed COPY rolls back
            with pytest.raises(
                psycopg.errors.NotNullViolation
            ):
                with conn.transaction():
                    load_trips(conn, batch)

            assert trip_count(conn) == before_failure

        # Test data must not remain in the database
        assert trip_count(conn) == initial


def test_repeated_zone_loading():

    with psycopg.connect(
        connect_timeout=5,
        autocommit=True,
    ) as conn:

        assert conn.execute(
            "SELECT current_database()"
        ).fetchone()[0] == "nibm_l02_fixture"

        zones = [
            (999001, "Test Borough", "Test Zone", None)
        ]

        with conn.transaction(force_rollback=True):

            assert load_zones(conn, zones) == 1
            assert load_zones(conn, zones) == 0

            count = conn.execute(
                """
                SELECT COUNT(*)
                FROM raw.taxi_zones
                WHERE location_id = 999001
                """
            ).fetchone()[0]

            assert count == 1