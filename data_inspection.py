
from pathlib import Path
import pandas as pd

# ---------------------------------------------------------
# RESULT PREDICTOR
# Phase 1: Data Inspection and Cleaning
# ---------------------------------------------------------

DATA_PATH = Path("data/student-mat.csv")
CLEANED_PATH = Path("data/student-mat-cleaned.csv")

# These are the only four model input features, in the
# exact order specified in the project blueprint.
FEATURES = ["studytime", "absences", "freetime", "health"]
TARGET_SOURCE = "G3"
REQUIRED_COLUMNS = FEATURES + [TARGET_SOURCE]

# Expected ranges from the project specification.
VALID_RANGES = {
    "studytime": (1, 4),
    "absences": (0, float("inf")),
    "freetime": (1, 5),
    "health": (1, 5),
    "G3": (0, 20),
}

# All five required fields must contain whole-number values.
INTEGER_COLUMNS = REQUIRED_COLUMNS


def load_dataset(path):
    """Detect the CSV delimiter and verify required columns."""
    if not path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {path}\n"
            "Make sure student-mat.csv is inside the data folder "
            "and run this script from the project root."
        )

    # The UCI file is commonly semicolon-delimited.
    # Test likely delimiters and verify the actual column names.
    candidates = [";", ",", "\t"]
    valid_loads = []

    for delimiter in candidates:
        try:
            candidate_df = pd.read_csv(path, sep=delimiter)

            # Remove accidental surrounding spaces in column names.
            candidate_df.columns = candidate_df.columns.str.strip()

            present = sum(
                col in candidate_df.columns for col in REQUIRED_COLUMNS
            )

            if present == len(REQUIRED_COLUMNS):
                valid_loads.append(
                    (present, len(candidate_df.columns),
                     delimiter, candidate_df)
                )
        except (pd.errors.ParserError, UnicodeDecodeError, ValueError):
            continue

    if not valid_loads:
        raise ValueError(
            "Could not load the dataset with a supported delimiter "
            "and find all required columns.\n"
            f"Required columns: {REQUIRED_COLUMNS}\n"
            "Check the CSV file and its header."
        )

    # Prefer the verified load with the most parsed columns.
    valid_loads.sort(key=lambda item: (item[0], item[1]), reverse=True)
    _, _, delimiter, df = valid_loads[0]

    print(f"Verified CSV delimiter: {repr(delimiter)}")
    return df


def inspect_dataset(df):
    """Print the original dataset's structure and quality checks."""
    print("\n" + "=" * 65)
    print("1. ORIGINAL DATASET OVERVIEW")
    print("=" * 65)

    print(f"Rows: {df.shape[0]}")
    print(f"Columns: {df.shape[1]}")

    print("\nColumn names:")
    print(df.columns.tolist())

    print("\nFirst five rows:")
    print(df.head().to_string())

    print("\nData types:")
    print(df.dtypes.to_string())

    print("\nMissing values by column (non-zero only):")
    missing = df.isnull().sum()
    missing = missing[missing > 0]

    if missing.empty:
        print("No missing values detected in the original dataset.")
    else:
        print(missing.to_string())

    duplicate_count = int(df.duplicated().sum())
    print(f"\nExact duplicate rows: {duplicate_count}")

    print("\nRequired column checks:")
    for column in REQUIRED_COLUMNS:
        if column in df.columns:
            print(f"  [OK] {column} exists")
        else:
            print(f"  [ERROR] {column} is missing")

    print("\nOriginal data types and descriptive statistics "
          "for required columns:")
    print(df[REQUIRED_COLUMNS].describe(include="all").to_string())


def clean_dataset(df):
    """
    Clean a separate copy of the dataset.

    Rows with missing, non-numeric, non-integer, or out-of-range
    values in the required features or G3 are excluded from the
    cleaned copy. Exact duplicate rows are removed from that copy.
    The original CSV is never overwritten.
    """
    print("\n" + "=" * 65)
    print("2. VALIDATION AND CLEANING")
    print("=" * 65)

    cleaned = df.copy()

    # Convert required columns to numeric values.
    # Invalid text becomes NaN so it can be identified explicitly.
    for column in REQUIRED_COLUMNS:
        cleaned[column] = pd.to_numeric(
            cleaned[column], errors="coerce"
        )

    invalid_masks = {}

    for column in REQUIRED_COLUMNS:
        values = cleaned[column]

        # Missing and non-numeric values become NaN.
        invalid = values.isna()

        # Values must be whole numbers for these fields.
        invalid = invalid | (values.notna() & (values % 1 != 0))

        minimum, maximum = VALID_RANGES[column]
        invalid = invalid | (
            values.notna()
            & ((values < minimum) | (values > maximum))
        )

        invalid_masks[column] = invalid

        print(
            f"{column}: "
            f"{int(invalid.sum())} rows have missing, non-integer, "
            "or out-of-range values."
        )

    # A row is invalid if any required column is invalid.
    invalid_any = pd.DataFrame(invalid_masks).any(axis=1)
    invalid_row_count = int(invalid_any.sum())

    print(f"\nRows excluded for invalid required values: "
          f"{invalid_row_count}")

    # Exclude invalid rows only from the separate cleaned copy.
    cleaned = cleaned.loc[~invalid_any].copy()

    # Remove exact duplicate records from the cleaned copy.
    duplicates_removed = int(cleaned.duplicated().sum())
    if duplicates_removed:
        cleaned = cleaned.drop_duplicates().copy()

    print(f"Exact duplicate rows removed from cleaned copy: "
          f"{duplicates_removed}")

    # Target mapping: G3 >= 10 is Pass (1); otherwise Fail (0).
    cleaned["pass_fail"] = (cleaned["G3"] >= 10).astype(int)

    # Check the target mapping at the threshold.
    assert (cleaned.loc[cleaned["G3"] >= 10, "pass_fail"] == 1).all()
    assert (cleaned.loc[cleaned["G3"] < 10, "pass_fail"] == 0).all()

    # Confirm the agreed feature names and order are present.
    assert FEATURES == ["studytime", "absences", "freetime", "health"]
    assert all(column in cleaned.columns for column in FEATURES)
    assert TARGET_SOURCE not in FEATURES

    print("\n" + "=" * 65)
    print("3. VALIDATION RESULTS")
    print("=" * 65)

    print(f"Rows before cleaning: {len(df)}")
    print(f"Rows after cleaning:  {len(cleaned)}")
    print(f"Rows removed overall: {len(df) - len(cleaned)}")

    print("\nFeature ranges in the cleaned data:")
    for column in FEATURES:
        print(
            f"  {column}: min={cleaned[column].min()}, "
            f"max={cleaned[column].max()}"
        )

    print(
        f"  G3: min={cleaned['G3'].min()}, "
        f"max={cleaned['G3'].max()}"
    )

    print("\nPass/Fail target distribution:")
    labels = cleaned["pass_fail"].map({1: "Pass", 0: "Fail"})
    counts = labels.value_counts().reindex(
        ["Pass", "Fail"], fill_value=0
    )

    for label, count in counts.items():
        percentage = (count / len(cleaned) * 100) if len(cleaned) else 0
        print(f"  {label}: {count} rows ({percentage:.2f}%)")

    print("\nCleaning decisions:")
    print("1. The original CSV is preserved unchanged.")
    print("2. Required fields are converted to numeric values.")
    print("3. Rows with missing, non-integer, or out-of-range "
          "required values are excluded from the cleaned copy.")
    print("4. Exact duplicate rows are removed from the cleaned copy.")
    print("5. Other columns are retained; their missing values are "
          "reported during inspection but are not cleaned here.")
    print("6. pass_fail is derived from G3 >= 10; G3 is not a feature.")
    print("7. The four model features are kept in the specified order.")

    # Save the cleaned dataset separately.
    cleaned.to_csv(CLEANED_PATH, index=False)

    print(f"\nCleaned dataset saved to: {CLEANED_PATH}")
    print("Phase 1 inspection and cleaning completed.")

    return cleaned


def main():
    print("=" * 65)
    print("RESULT PREDICTOR - PHASE 1")
    print("Data Inspection and Cleaning")
    print("=" * 65)

    df = load_dataset(DATA_PATH)
    inspect_dataset(df)
    clean_dataset(df)


if __name__ == "__main__":
    main()
