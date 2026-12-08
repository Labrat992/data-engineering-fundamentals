import polars as pl


def clean_trips(source: pl.DataFrame) -> pl.DataFrame:
    """Apply the Lecture 02 cleaning policy and return SQL-aligned columns."""
    # TODO: Normalize the supplied TLC fields, cast to the documented types
    # and apply the timestamp and distance rules in docs/datasets.md.
    raise NotImplementedError("Transform TODO: normalize and filter the source rows.")
