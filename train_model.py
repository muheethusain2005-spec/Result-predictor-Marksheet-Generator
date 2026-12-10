
from pathlib import Path

import joblib
import pandas as pd

from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
)
from sklearn.model_selection import train_test_split


# --------------------------------------------------
# 1. Project paths and configuration
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

DATA_PATH = BASE_DIR / "data" / "student-mat-cleaned.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "student_model.joblib"

FEATURES = ["studytime", "absences", "freetime", "health"]
TARGET_SOURCE = "G3"
TARGET_NAME = "pass_fail"

TEST_SIZE = 0.20
RANDOM_STATE = 42


def main():
    print("=" * 65)
    print("RESULT PREDICTOR - PHASE 2")
    print("MODEL TRAINING AND EVALUATION")
    print("=" * 65)

    # --------------------------------------------------
    # 2. Load the cleaned dataset
    # --------------------------------------------------

    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}\n"
            "Ensure data/student-mat-cleaned.csv exists."
        )

    # Automatically detect comma or semicolon delimiters.
    df = pd.read_csv(DATA_PATH, sep=None, engine="python")
    df.columns = df.columns.str.strip()

    print(f"\nDataset: {DATA_PATH.name}")
    print(f"Original rows loaded: {len(df)}")
    print(f"Columns detected: {len(df.columns)}")

    # --------------------------------------------------
    # 3. Validate required columns
    # --------------------------------------------------

    required_columns = FEATURES + [TARGET_SOURCE]
    missing_columns = [
        col for col in required_columns if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}\n"
            f"Columns found: {df.columns.tolist()}\n"
            "Check the cleaned CSV and its delimiter."
        )

    # Only use the four specified features and G3.
    # Other dataset columns are deliberately excluded.
    data = df[required_columns].copy()

    # Convert required columns to numeric values.
    for column in required_columns:
        data[column] = pd.to_numeric(
            data[column], errors="coerce"
        )

    # --------------------------------------------------
    # 4. Check missing values and valid ranges
    # --------------------------------------------------

    valid_rows = data.notna().all(axis=1)

    # Dataset feature definitions from the project blueprint.
    valid_rows &= data["studytime"].isin([1, 2, 3, 4])
    valid_rows &= data["absences"].ge(0)
    valid_rows &= data["absences"].mod(1).eq(0)
    valid_rows &= data["freetime"].isin([1, 2, 3, 4, 5])
    valid_rows &= data["health"].isin([1, 2, 3, 4, 5])

    # G3 is a grade on the dataset's 0-20 scale.
    valid_rows &= data["G3"].between(0, 20)
    valid_rows &= data["G3"].mod(1).eq(0)

    removed_rows = int((~valid_rows).sum())

    if removed_rows:
        print(
            f"Rows excluded due to missing, nonnumeric, "
            f"or invalid required values: {removed_rows}"
        )

    data = data.loc[valid_rows].copy()

    if data.empty:
        raise ValueError(
            "No valid rows remain after validation. "
            "Check your cleaned CSV."
        )

    # --------------------------------------------------
    # 5. Create the Pass/Fail target
    # --------------------------------------------------

    # G3 >= 10: Pass (1)
    # G3 < 10: Fail (0)
    data[TARGET_NAME] = (data[TARGET_SOURCE] >= 10).astype(int)

    print(f"Valid rows available: {len(data)}")
    print("\nTarget distribution:")
    print(
        data[TARGET_NAME]
        .map({0: "Fail", 1: "Pass"})
        .value_counts()
        .reindex(["Fail", "Pass"], fill_value=0)
        .to_string()
    )

    # --------------------------------------------------
    # 6. Prepare X and y
    # --------------------------------------------------

    # Exact feature names and order required by the blueprint.
    X = data[FEATURES]
    y = data[TARGET_NAME]

    if y.nunique() < 2:
        raise ValueError(
            "Training requires both Pass and Fail examples. "
            "Only one target class is present."
        )

    # Use stratification when both classes can be represented
    # in the training and test sets.
    class_counts = y.value_counts()
    number_of_classes = len(class_counts)
    test_rows = int(len(data) * TEST_SIZE)
    train_rows = len(data) - test_rows

    can_stratify = (
        class_counts.min() >= 2
        and test_rows >= number_of_classes
        and train_rows >= number_of_classes
    )

    stratify_target = y if can_stratify else None

    if not can_stratify:
        print(
            "\nWarning: Stratified splitting is not feasible "
            "for this dataset. Using an ordinary split."
        )

    # --------------------------------------------------
    # 7. Split into training and testing sets
    # --------------------------------------------------

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
        stratify=stratify_target,
    )

    print("\nData split:")
    print(f"Training samples: {len(X_train)}")
    print(f"Testing samples:  {len(X_test)}")
    print(f"Input features:   {FEATURES}")

    # --------------------------------------------------
    # 8. Train the Random Forest model
    # --------------------------------------------------

    model = RandomForestClassifier(
        n_estimators=100,
        random_state=RANDOM_STATE,
    )

    print("\nTraining RandomForestClassifier...")
    model.fit(X_train, y_train)

    # --------------------------------------------------
    # 9. Evaluate on held-out test data
    # --------------------------------------------------

    y_pred = model.predict(X_test)

    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(
        y_test, y_pred, zero_division=0
    )
    recall = recall_score(
        y_test, y_pred, zero_division=0
    )
    f1 = f1_score(
        y_test, y_pred, zero_division=0
    )

    print("\n" + "=" * 65)
    print("HELD-OUT TEST RESULTS")
    print("=" * 65)

    print(f"Accuracy:  {accuracy:.4f} ({accuracy * 100:.2f}%)")
    print(f"Precision: {precision:.4f}")
    print(f"Recall:    {recall:.4f}")
    print(f"F1-score:  {f1:.4f}")

    # Rows = actual class; columns = predicted class.
    matrix = confusion_matrix(
        y_test, y_pred, labels=[0, 1]
    )

    matrix_df = pd.DataFrame(
        matrix,
        index=["Actual Fail (0)", "Actual Pass (1)"],
        columns=["Predicted Fail (0)", "Predicted Pass (1)"],
    )

    print("\nConfusion Matrix:")
    print(matrix_df.to_string())

    print("\nClassification Report:")
    print(
        classification_report(
            y_test,
            y_pred,
            labels=[0, 1],
            target_names=["Fail", "Pass"],
            zero_division=0,
        )
    )

    # --------------------------------------------------
    # 10. Save the trained model
    # --------------------------------------------------

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, MODEL_PATH)

    print("=" * 65)
    print("MODEL SAVED SUCCESSFULLY")
    print(f"Location: {MODEL_PATH}")
    print(f"Features: {FEATURES}")
    print("Target: G3 >= 10 -> Pass (1); G3 < 10 -> Fail (0)")
    print("=" * 65)


if __name__ == "__main__":
    main()
