from pathlib import Path
import polars as pl
import sys
import logging
from .normalization.phone_number import normalize as phone_number_normalize
from .normalization.date import normalize as date_normalize

logger = logging.getLogger(__name__)

TARGET_SCHEMA = {"id": pl.Utf8, "phone": pl.Utf8, "dob": pl.Utf8}


def _main(data_file_path: Path) -> None:
    if not data_file_path.is_file():
        raise FileNotFoundError(f"The file {data_file_path} does not exist.")

    # Lazy load the CSV file
    df = pl.read_csv(
        data_file_path, has_header=True, separator=";", schema=TARGET_SCHEMA
    )

    # Offset line numbers by 2 to account for header and 0-indexing
    df = df.with_row_index("line_number", offset=2)

    # Get normalized columns for phone number and gob
    df = df.with_columns(
        pl.col("phone")
        .map_elements(
            phone_number_normalize,
            pl.Struct({"normalized_value": pl.Utf8, "error": pl.Utf8}),
        )
        .alias("phone_normalization_result"),
        pl.col("dob")
        .map_elements(
            date_normalize, pl.Struct({"normalized_value": pl.Utf8, "error": pl.Utf8})
        )
        .alias("dob_normalization_result"),
    )

    df = (
        df.with_columns(
            pl.col("phone_normalization_result")
            .struct.field("normalized_value")
            .alias("phone_normalized"),
            pl.col("phone_normalization_result")
            .struct.field("error")
            .alias("phone_normalization_error"),
            pl.col("dob_normalization_result")
            .struct.field("normalized_value")
            .alias("dob_normalized"),
            pl.col("dob_normalization_result")
            .struct.field("error")
            .alias("dob_normalization_error"),
        )
        .drop("phone_normalization_result")
        .drop("dob_normalization_result")
    )

    # Keep valid rows and select proper columns
    df_normalized = df.filter(
        pl.col("phone_normalized").is_not_null()
        & pl.col("dob_normalized").is_not_null()
    ).select(
        [
            pl.col("id"),
            pl.col("phone_normalized").alias("phone"),
            pl.col("dob_normalized").alias("dob"),
        ]
    )

    # Print summary
    with pl.Config(tbl_rows=-1, tbl_cols=-1, fmt_str_lengths=60):
        logger.info("Number of  processed rows: %d", df.height)
        logger.info("Number of successfully normalized rows: %d", df_normalized.height)
        df_phone_errors = df.filter(pl.col("phone_normalized").is_null()).select(
            [
                pl.col("line_number"),
                pl.col("phone"),
                pl.col("phone_normalization_error").alias("error"),
            ]
        )
        df_dob_errors = df.filter(pl.col("dob_normalized").is_null()).select(
            [
                pl.col("line_number"),
                pl.col("dob"),
                pl.col("dob_normalization_error").alias("error"),
            ]
        )
        logger.info("Phone normalization errors:")
        logger.info(df_phone_errors)
        logger.info("DOB normalization errors:")
        logger.info(df_dob_errors)

    # Save results
    df_normalized.write_csv(
        data_file_path.parent / f"normalized_{data_file_path.name}", separator=";"
    )


def main() -> None:
    stdout_handler = logging.StreamHandler(sys.stdout)
    stdout_handler.setLevel(logging.INFO)
    stderr_handler = logging.StreamHandler(sys.stdout)
    stderr_handler.setLevel(logging.ERROR)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[stdout_handler, stderr_handler],
    )

    if len(sys.argv) != 2:
        print(
            "Missing path file parameter. Usage: python -m normalize_contacts <data_file_path>"
        )
        sys.exit(1)

    _main(Path(sys.argv[1]))


if __name__ == "__main__":
    main()
