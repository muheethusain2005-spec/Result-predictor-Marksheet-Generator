import io
from pathlib import Path
import re
from utils.cr_parser import parse_cr_report
import joblib
import pandas as pd
from flask import Flask, render_template, request

from recommendations import generate_recommendations

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB max PDF upload

# Resolve the model path relative to this file.
BASE_DIR = Path(__file__).resolve().parent
MODEL_PATH = BASE_DIR / "models" / "student_model.joblib"

# Keep this feature order identical to train_model.py.
FEATURE_NAMES = [
    "studytime",
    "absences",
    "freetime",
    "health",
]

# Load the trained model once when the application starts.
model = None
model_error = None

try:
    if not MODEL_PATH.is_file():
        raise FileNotFoundError(
            f"Model file not found: {MODEL_PATH}"
        )

    model = joblib.load(MODEL_PATH)

    if not callable(getattr(model, "predict", None)):
        raise ValueError(
            "The saved model does not support prediction."
        )

except Exception as exc:
    model_error = str(exc)
    app.logger.error("Could not load the model: %s", exc)


def validate_inputs(form):
    """
    Validate all four submitted fields.

    Returns:
        (values, None) when valid.
        (None, error_message) when invalid.
    """
    required_fields = [
        "studytime",
        "absences",
        "freetime",
        "health",
    ]

    values = {}

    for field in required_fields:
        raw_value = form.get(field, "").strip()

        if not raw_value:
            return None, (
                f"Please provide a value for {field}."
            )

        try:
            # Reject decimals, text, and other malformed values.
            value = int(raw_value)
        except (ValueError, TypeError):
            return None, (
                f"{field} must be a whole number."
            )

        values[field] = value

    # Validate each feature against the project specification.
    if not 1 <= values["studytime"] <= 4:
        return None, (
            "Study time must be between 1 and 4."
        )

    if values["absences"] < 0:
        return None, (
            "Absences must be zero or a positive whole number."
        )

    if not 1 <= values["freetime"] <= 5:
        return None, (
            "Free time must be between 1 and 5."
        )

    if not 1 <= values["health"] <= 5:
        return None, (
            "Health rating must be between 1 and 5."
        )

    return values, None


@app.route("/", methods=["GET"])
def home():
    """Display the input form."""
    return render_template(
        "index.html",
        error=None,
        model_error=model_error,
        values={},
        prediction=None,
        recommendations=[],
    )


@app.route("/predict", methods=["POST"])
def predict():
    """Validate inputs, predict the outcome, and generate tips."""

    values, validation_error = validate_inputs(request.form)

    if validation_error:
        return render_template(
            "index.html",
            error=validation_error,
            model_error=model_error,
            values=request.form,
            prediction=None,
            recommendations=[],
        ), 400

    if model is None:
        return render_template(
            "index.html",
            error=(
                "The prediction model is unavailable. "
                "Please check the model file and restart the app."
            ),
            model_error=model_error,
            values=values,
            prediction=None,
            recommendations=[],
        ), 503

    try:
        # Create a one-row DataFrame with the exact training
        # feature names and order.
        input_data = pd.DataFrame(
            [[
                values["studytime"],
                values["absences"],
                values["freetime"],
                values["health"],
            ]],
            columns=FEATURE_NAMES,
        )

        predicted_label = int(model.predict(input_data)[0])

        if predicted_label == 1:
            prediction = "Likely Pass"
        elif predicted_label == 0:
            prediction = "Likely Fail"
        else:
            raise ValueError(
                "The model returned an unexpected class label."
            )

        # Generate study tips separately from the ML prediction.
        recommendations = generate_recommendations(
            studytime=values["studytime"],
            absences=values["absences"],
            freetime=values["freetime"],
            health=values["health"],
        )

        return render_template(
            "index.html",
            error=None,
            model_error=None,
            values=values,
            prediction=prediction,
            recommendations=recommendations,
        )

    except Exception:
        app.logger.exception("Prediction processing failed.")

        return render_template(
            "index.html",
            error=(
                "Sorry, the prediction could not be completed. "
                "Please check the model and input values, "
                "then try again."
            ),
            model_error=None,
            values=values,
            prediction=None,
            recommendations=[],
        ), 500

def format_marksheet_display(student: dict) -> tuple[list[str], str, str]:
    """Format institute header lines, CLASS, and SEM for marksheet_output.html."""
    raw_inst = student.get("institute_name") or (
        "MATOSHRI PRATISHTHAN GROUP OF INSTITUTIONS\n"
        "SCHOOL OF ENGINEERING\n"
        "DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING"
    )
    header_lines = [line.strip() for line in raw_inst.splitlines() if line.strip()]

    sem_raw = (student.get("semester") or "").upper()
    branch_raw = (student.get("branch") or "").upper()
    exam_raw = (student.get("examination") or "").upper()
    session_raw = (student.get("session") or "").upper()

    sem_num_map = {
        "1": ("1st YEAR", "FIRST"),
        "2": ("1st YEAR", "SECOND"),
        "3": ("2nd YEAR", "THIRD"),
        "4": ("2nd YEAR", "FOURTH"),
        "5": ("3rd YEAR", "FIFTH"),
        "6": ("3rd YEAR", "SIXTH"),
        "7": ("FINAL YEAR", "SEVENTH"),
        "8": ("FINAL YEAR", "EIGHTH"),
    }

    # Check both student['semester'] and student['examination'] for the semester number
    sem_source = f"{sem_raw} {exam_raw}"
    year_label, sem_word = "1st YEAR", "FIRST"
    for digit, (yr, word) in sem_num_map.items():
        if re.search(rf"(?:SEMESTER\s*-?\s*|SEM\s*-?\s*|_){digit}\b", sem_source) or digit in sem_raw:
            year_label, sem_word = yr, word
            break

    # Extract session from student['session'] or student['examination'] if empty
    if not session_raw:
        sess_match = re.search(r"((?:SUMMER|WINTER)\s+\d{4})", exam_raw)
        if sess_match:
            session_raw = sess_match.group(1)

    clean_session = re.sub(r"\s*\(SUPPLY\.?\)", "", session_raw).strip()

    combined_branch = f"{branch_raw} {exam_raw}"
    if (
        "ARTIFICIAL INTELLIGENCE" in combined_branch
        or "AI AND ML" in combined_branch
        or "AIML" in combined_branch
        or "AI & ML" in combined_branch
    ):
        short_branch = "CSE(AIML)"
    elif "COMPUTER" in combined_branch or "CSE" in combined_branch:
        short_branch = "CSE"
    else:
        short_branch = branch_raw.replace("B.TECH", "").strip(" ()") or "CSE(AIML)"

    display_class = f"{year_label} {short_branch}".strip()
    display_sem = f"{sem_word} SEM ({clean_session})".strip() if clean_session else f"{sem_word} SEM"
    return header_lines, display_class, display_sem

@app.errorhandler(413)
def file_too_large(_error):
    return render_template(
        "marksheet.html",
        error="Uploaded PDF is too large (maximum allowed size is 25 MB).",
        success_message=None,
        prn=request.form.get("prn", "").strip(),
    ), 413


@app.route("/marksheet", methods=["GET", "POST"])
def marksheet():
    """Display, validate, parse bulk CR Report PDF in memory, and render A4 marksheet."""
    if request.method == "GET":
        return render_template(
            "marksheet.html",
            error=None,
            success_message=None,
            prn="",
        )

    raw_prn = request.form.get("prn", "").strip()
    prn = re.sub(r"[\s\-]+", "", raw_prn)
    pdf_file = request.files.get("result_pdf")

    if not pdf_file or not pdf_file.filename:
        return render_template(
            "marksheet.html",
            error="Please select a Bulk Result PDF file (.pdf) to upload.",
            success_message=None,
            prn=raw_prn,
        ), 400

    if not pdf_file.filename.lower().endswith(".pdf"):
        return render_template(
            "marksheet.html",
            error="Invalid file format. Only .pdf files are accepted.",
            success_message=None,
            prn=raw_prn,
        ), 400

    if not prn:
        return render_template(
            "marksheet.html",
            error="Please enter a valid Student PRN / Seat No.",
            success_message=None,
            prn=raw_prn,
        ), 400

    if not re.fullmatch(r"\d{12,16}", prn):
        return render_template(
            "marksheet.html",
            error="PRN / Seat No. must be a 12 to 16 digit number (e.g., 24021161911009).",
            success_message=None,
            prn=raw_prn,
        ), 400

    try:
        pdf_bytes = pdf_file.read()
        if not pdf_bytes or not pdf_bytes.startswith(b"%PDF-"):
            return render_template(
                "marksheet.html",
                error="The uploaded file is empty or not a valid PDF document.",
                success_message=None,
                prn=raw_prn,
            ), 400

        pdf_stream = io.BytesIO(pdf_bytes)
        parsed = parse_cr_report(pdf_stream, target_prn=prn)
        student = parsed["student"]
        header_lines, display_class, display_sem = format_marksheet_display(student)

        return render_template(
            "marksheet_output.html",
            student=student,
            metadata=parsed["metadata"],
            header_lines=header_lines,
            display_class=display_class,
            display_sem=display_sem,
        )

    except ValueError as exc:
        return render_template(
            "marksheet.html",
            error=str(exc),
            success_message=None,
            prn=raw_prn,
        ), 404

    except Exception as exc:
        app.logger.exception("Marksheet generation failed.")
        return render_template(
            "marksheet.html",
            error=f"Could not process the uploaded PDF: {exc}",
            success_message=None,
            prn=raw_prn,
        ), 500
    
if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5001,
        debug=False,
    )