from pathlib import Path

import polars as pl


def extract_trips(source: Path, *, month: str, download: bool) -> pl.DataFrame:
    """Read a local Parquet file, downloading the requested month if allowed."""
    # TODO: Use the official TLC URL for a missing default file. Download to a
    # temporary path with a timeout before publishing it at the source path.
    raise NotImplementedError("Extract TODO: read the local or downloaded Parquet file.")
