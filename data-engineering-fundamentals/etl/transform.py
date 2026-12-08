import polars as pl


def local_timestamp(source, column):
    expr = pl.col(column)
    dtype = source.schema[column]

    if dtype == pl.String:
        return (
            expr.str.replace("T", " ", literal=True)
            .str.to_datetime(
                format="%Y-%m-%d %H:%M:%S%.f",
                time_unit="us",
                strict=False,
            )
        )

    if isinstance(dtype, pl.Datetime):
        return expr.dt.replace_time_zone(None).cast(
            pl.Datetime("us")
        )

    return pl.lit(None, dtype=pl.Datetime("us"))


def money(column):
    return (
        pl.col(column)
        .cast(pl.Float64, strict=False)
        .round(2)
        .cast(pl.String)
        .cast(pl.Decimal(14, 2), strict=False)
    )


def clean_trips(source: pl.DataFrame) -> pl.DataFrame:

    trips = source.select(
        pl.col("VendorID")
        .cast(pl.Int32, strict=False)
        .alias("vendor_id"),

        local_timestamp(source, "tpep_pickup_datetime")
        .alias("pickup_datetime"),

        local_timestamp(source, "tpep_dropoff_datetime")
        .alias("dropoff_datetime"),

        pl.col("passenger_count")
        .cast(pl.Int32, strict=False),

        pl.col("trip_distance")
        .cast(pl.Float64, strict=False),

        pl.col("PULocationID")
        .cast(pl.Int32, strict=False)
        .alias("pickup_location_id"),

        pl.col("DOLocationID")
        .cast(pl.Int32, strict=False)
        .alias("dropoff_location_id"),

        pl.col("payment_type")
        .cast(pl.Int32, strict=False),

        money("fare_amount"),
        money("tip_amount"),
        money("total_amount"),
    )

    return trips.filter(
        pl.col("pickup_datetime").is_not_null()
        & pl.col("dropoff_datetime").is_not_null()
        & (
            pl.col("dropoff_datetime")
            >= pl.col("pickup_datetime")
        )
        & (
            pl.col("trip_distance").is_null()
            | (pl.col("trip_distance") >= 0)
        )
    )
