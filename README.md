# Result Predictor & DBATU Marksheet Generator

A locally running Flask web application with two integrated academic tools:
1. **ML Result Predictor:** Estimates whether a student is likely to pass or fail based on selected study-habit and student-related inputs, paired with practical study suggestions generated using transparent, rule-based Python logic.
2. **DBATU Marksheet Generator:** Parses official Dr. Babasaheb Ambedkar Technological University (DBATU) bulk CR Report PDFs by student PRN and generates an A4 print-ready individual Statement of Marks.

> **Educational prototype:** ML predictions are estimates based on a limited public dataset and must not be used for official grading or consequential decisions about students. Generated marksheets are formatted representations extracted from uploaded bulk CR Report PDFs for academic convenience.

## Table of Contents

- [Problem Statement](#problem-statement)
- [Project Objectives](#project-objectives)
- [Features](#features)
- [Technologies Used](#technologies-used)
- [Dataset Description](#dataset-description)
- [Data Preprocessing and Validation](#data-preprocessing-and-validation)
- [Machine Learning Model](#machine-learning-model)
- [Input Features and Target Definition](#input-features-and-target-definition)
- [Model Evaluation](#model-evaluation)
- [Rule-Based Study Recommendations](#rule-based-study-recommendations)
- [DBATU Bulk CR Report Marksheet Generator](#dbatu-bulk-cr-report-marksheet-generator)
- [System Architecture](#system-architecture)
- [Project Folder Structure](#project-folder-structure)
- [Installation and Setup on macOS](#installation-and-setup-on-macos)
- [Running the Application](#running-the-application)
- [How to Use the Website](#how-to-use-the-website)
- [Testing and Verification](#testing-and-verification)
- [Screenshots](#screenshots)
- [Limitations](#limitations)
- [Future Scope](#future-scope)
- [Credits and References](#credits-and-references)

## Problem Statement

Students' academic performance can be influenced by several factors, including study habits, attendance, available free time, and well-being. Understanding these factors can help students reflect on their learning routines. Additionally, reviewing individual semester grades from multi-page university bulk result sheets (CR Reports) requires manual lookup and formatting.

This project combines:
1. A Machine Learning approach to estimate a student's likely Pass or Fail category using four selected inputs from the UCI Student Performance Mathematics dataset alongside rule-based Python study suggestions.
2. An automated PDF parsing and rendering pipeline (`utils/cr_parser.py`) to extract individual student records from DBATU bulk CR Report PDFs and display them in an A4 print-ready Statement of Marks format.

The application is intended for learning, demonstration, and personal academic reference purposes. It does not replace teachers' judgement, official university transcripts, or formal assessment.

## Project Objectives

1. Inspect and prepare the Student Performance Mathematics dataset for model development.
2. Train a baseline Random Forest classification model using selected student-related features.
3. Build a local web application using Flask with a cohesive dark-themed UI.
4. Accept four student inputs through an HTML form, pass them to the trained model, and display a likely Pass or Fail prediction.
5. Generate understandable study suggestions using offline, rule-based Python logic.
6. Parse DBATU bulk CR Report PDFs dynamically by PRN to extract subject catalogs, grades, credits, totals, and SGPA.
7. Render an A4 print-ready Statement of Marks (`templates/marksheet_output.html`) with one-click print/PDF export.
8. Validate inputs and test both integrated modules side by side.

## Features

- Local website powered by Python and Flask (`127.0.0.1:5001`).
- **ML Result Predictor (`/`):**
  - Four student input fields: weekly study-time category, number of absences, free time after school, and self-reported health rating.
  - Random Forest classification model saved with Joblib (`models/student_model.joblib`).
  - Likely Pass / Likely Fail result display with separate offline rule-based study suggestions.
  - Server-side validation for missing, non-integer, and out-of-range values.
- **Generate Marksheet (`/marksheet`):**
  - Secure upload of DBATU bulk CR Report `.pdf` files and lookup by Student PRN / Seat No.
  - Dynamic extraction of examination metadata, subject codes/names/credits, student full name, class (`CSE(AIML)`), subject-wise grades, earned credits, total marks, result status (`PASS`, `FAIL`, `COPYCASE`), and SGPA.
  - Official A4 print-ready Statement of Marks layout (`@media print`) with one-click Print / Save as PDF support.
- Dark navy/cyan/purple responsive frontend with seamless header navigation between both tools.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Application, PDF parsing, and model-development programming language |
| Flask | Local web application, file upload handling, and routing |
| pdfplumber | Dynamic table and text extraction from DBATU bulk CR Report PDFs |
| pandas | Dataset handling and model-input DataFrame |
| scikit-learn | Random Forest training, data splitting, and evaluation metrics |
| joblib | Saving and loading the trained model |
| HTML | Website structure, upload forms, and A4 marksheet template |
| CSS | Dark-themed UI styling and `@media print` A4 page formatting |
| JavaScript | Browser-side form interactions, validation, and print triggers |

## Dataset Description

The ML Result Predictor uses the **Student Performance Mathematics dataset** (`student-mat.csv`) from the UCI Machine Learning Repository.

The project copy inspected during development contains:

- 395 student records.
- 33 columns.
- Semicolon (`;`) as the original CSV delimiter.

The dataset contains student-related information and academic results. This project deliberately uses only four input features and the final Mathematics grade (`G3`) to construct the classification target.

The project includes:
- `data/student-mat.csv` — original Mathematics CSV file.
- `data/student-mat-cleaned.csv` — project-prepared CSV used by the training script.

## Data Preprocessing and Validation

The project includes `data_inspection.py` for dataset inspection and preparation. The training script then performs checks on the columns and values required for modelling.

The training workflow:

1. Loads `data/student-mat-cleaned.csv`.
2. Detects the CSV delimiter when reading the cleaned file.
3. Checks that the four selected input columns and `G3` are present.
4. Converts the required columns to numeric values.
5. Excludes rows with missing, non-numeric, or invalid required values.
6. Validates the ranges of the four features and the `G3` grade.
7. Creates the binary Pass/Fail target from `G3`.

The model-training script uses these validation rules:

- `studytime`: integer category from 1 to 4.
- `absences`: non-negative whole number.
- `freetime`: integer rating from 1 to 5.
- `health`: integer rating from 1 to 5.
- `G3`: whole-number grade from 0 to 20.

## Machine Learning Model

The project uses a **Random Forest Classifier** as its baseline model.

Training configuration in `train_model.py`:

| Parameter | Configuration |
|---|---|
| Algorithm | `RandomForestClassifier` |
| Number of trees | 100 |
| Training split | 80% |
| Testing split | 20% |
| Random state | 42 |
| Input columns | `studytime`, `absences`, `freetime`, `health` |
| Target source column | `G3` |
| Saved model | `models/student_model.joblib` |

The training script uses a stratified train/test split when the class counts and split sizes allow it. The trained model is saved using Joblib. The Flask application loads this saved model when it starts.

## Input Features and Target Definition

### Input features

| Feature | Description | Accepted input |
|---|---|---|
| `studytime` | Weekly study-time category | 1–4 |
| `absences` | Number of school absences | 0 or a positive whole number |
| `freetime` | Free time after school | 1–5 |
| `health` | Self-reported health rating | 1–5 |

The study-time categories follow the dataset definitions:

- `1`: Less than 2 hours per week.
- `2`: 2–5 hours per week.
- `3`: 5–10 hours per week.
- `4`: More than 10 hours per week.

The free-time scale is 1 (very low) to 5 (very high). The health scale is self-reported from 1 (very poor) to 5 (very good); it is not a medical assessment.

### Target definition

The final Mathematics grade, `G3`, is converted into a binary target:

| Condition | Encoded target | Meaning |
|---|---:|---|
| `G3 >= 10` | 1 | Pass |
| `G3 < 10` | 0 | Fail |

The website displays the model output as **Likely Pass** or **Likely Fail**.

## Model Evaluation

The following are the recorded results from the project's held-out test evaluation. The test set contained **79 records**.

### Overall metrics

| Metric | Recorded result |
|---|---:|
| Accuracy | 0.6076 (60.76%) |
| Precision | 0.6964 |
| Recall | 0.7358 |
| F1-score | 0.7156 |

The precision, recall, and F1-score above are the metrics calculated by the training script using Pass (`1`) as the positive class.

### Confusion matrix

Rows represent actual classes and columns represent predicted classes.

| Actual class | Predicted Fail (0) | Predicted Pass (1) |
|---|---:|---:|
| Actual Fail (0) | 9 | 17 |
| Actual Pass (1) | 14 | 39 |

### Classification report

| Class | Precision | Recall | F1-score | Support |
|---|---:|---:|---:|---:|
| Fail | 0.39 | 0.35 | 0.37 | 26 |
| Pass | 0.70 | 0.74 | 0.72 | 53 |
| Accuracy | — | — | 0.61 | 79 |
| Macro average | 0.54 | 0.54 | 0.54 | 79 |
| Weighted average | 0.60 | 0.61 | 0.60 | 79 |

### Interpretation

The model correctly classified 48 of the 79 test records. Its recorded performance was stronger for the Pass class than for the Fail class. In particular, 17 actual Fail records were predicted as Pass in this test set.

The results show that this is a baseline model with meaningful limitations. The accuracy and class-wise results should be considered together; the overall accuracy alone does not describe the model's performance on each class.

## Rule-Based Study Recommendations

After the model prediction, the Flask backend separately calls `generate_recommendations()` from `recommendations.py`.

The recommendation function uses the submitted values to generate suggestions related to:

- Study time — building or maintaining a regular study routine.
- Absences — reviewing missed lessons and keeping up with classwork.
- Free time — balancing study with breaks and relaxation.
- Health — maintaining rest and healthy daily habits, and seeking appropriate support when concerned.

These suggestions are predefined Python rules. They are not generated by an AI service and are not explanations of why the Random Forest model made a particular prediction. The rules are illustrative and are not validated educational or medical conclusions.

## DBATU Bulk CR Report Marksheet Generator

The Marksheet Generator module (`utils/cr_parser.py`) automates the creation of individual Statement of Marks documents from official DBATU bulk CR Report PDFs.

### Parser Capabilities (`utils/cr_parser.py`)

- **Dynamic Subject Catalog Extraction:** Reads the PDF header/catalog dynamically to map all subject codes (e.g., 11 first-semester subjects) to their exact subject titles and credit weights without hardcoding course lists.
- **Institutional & Program Mapping:** Extracts institute codes and examination session details, resolving program titles such as `B.Tech (Computer Science and Engineering(Artificial Intelligence and Machine Learning))` cleanly to `CSE(AIML)`.
- **Multi-Row Student Block Parsing:** Locates the requested PRN across multi-page CR Reports and extracts:
  - Full student name
  - Subject-wise letter grades (`AA`, `AB`, `BB`, `BC`, `CC`, `CD`, `DD`, `DE`, `EE`, `FF`, `AB`)
  - Total credits, earned credits, total marks, overall result (`PASS`, `FAIL`, `COPYCASE`), and SGPA (`-` when failed or withheld)
- **A4 Print-Ready Output (`templates/marksheet_output.html`):** Renders institutional headers, student details, the subject grade table, current semester performance summary, and HOD / Principal signature blocks sized specifically for single-page A4 printing and PDF export.

## System Architecture

```text
User Browser
   |
   +--> [Route: / & /predict] ML Result Predictor
   |       |
   |       +--> HTML Form (templates/index.html)
   |       +--> Validate 4 inputs -> pandas DataFrame -> Random Forest (models/student_model.joblib)
   |       +--> Rule-based recommendations (recommendations.py)
   |       +--> Render Likely Pass / Likely Fail + Study Suggestions
   |
   +--> [Route: /marksheet] DBATU Marksheet Generator
           |
           +--> Upload Form (templates/marksheet.html): Bulk CR Report PDF + Student PRN
           +--> Validate file & PRN -> Parse PDF in memory/temp (utils/cr_parser.py via pdfplumber)
           +--> Render A4 Statement of Marks (templates/marksheet_output.html)
           +--> One-click Print / Save as A4 PDF


Result Predictor/
│
├── README.md
├── app.py
├── data_inspection.py
├── recommendations.py
├── train_model.py
│
├── data/
│   ├── student-mat.csv
│   └── student-mat-cleaned.csv
│
├── models/
│   └── student_model.joblib
│
├── utils/
│   ├── __init__.py
│   └── cr_parser.py
│
├── templates/
│   ├── index.html
│   ├── marksheet.html
│   └── marksheet_output.html
│
├── static/
│   ├── images/
│   ├── script.js
│   └── style.css
│
├── screenshots/
│   ├── homepage.png
│   └── prediction-result.png
│
└── .venv/                       # Local Python virtual environment