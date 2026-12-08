import polars as pl
from psycopg import Connection


TRIP_COLUMNS = [
    "vendor_id",
    "pickup_datetime",
    "dropoff_datetime",
    "passenger_count",
    "trip_distance",
    "pickup_location_id",
    "dropoff_location_id",
    "payment_type",
    "fare_amount",
    "tip_amount",
    "total_amount",
]


def load_trips(
    conn: Connection,
    trips: pl.DataFrame
) -> int:

    columns = ", ".join(TRIP_COLUMNS)

    with conn.cursor() as cursor:

        with cursor.copy(
            f"COPY raw.yellow_taxi_trips ({columns}) FROM STDIN"
        ) as copy:

            for row in trips.select(TRIP_COLUMNS).iter_rows():
                copy.write_row(row)

    return trips.height


def load_zones(
    conn: Connection,
    zones: list[tuple]
) -> int:

    with conn.cursor() as cursor:

        cursor.executemany(
            """
            INSERT INTO raw.taxi_zones
                (location_id, borough, zone, service_zone)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (location_id) DO NOTHING
            """,
            zones,
        )

        return cursor.rowcount
