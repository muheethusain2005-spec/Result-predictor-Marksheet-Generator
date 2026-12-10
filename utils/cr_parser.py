import re
from typing import Any, BinaryIO, Dict, List, Optional, Tuple, Union
import pdfplumber


# College code -> Official Marksheet Header Mapping
INSTITUTE_DIRECTORY: Dict[str, str] = {
    "02116": (
        "MATOSHRI PRATISHTHAN GROUP OF INSTITUTIONS\n"
        "SCHOOL OF ENGINEERING\n"
        "DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING"
    ),
}

# Words that belong to DBATU boilerplate / institute names / statuses, never a student's name
NON_NAME_WORDS = {
    "MATOSHRI",
    "PRATISHTHAN",
    "PRATISHTAN",
    "PRATISHTANS",
    "GROUP",
    "OF",
    "INSTITUTION",
    "INSTITUTIONS",
    "SCHOOL",
    "ENGINEERING",
    "AND",
    "MANAGEMENT",
    "DEPARTMENT",
    "COMPUTER",
    "SCIENCE",
    "INSTITUTE",
    "RECORD",
    "PASS",
    "FAIL",
    "COPYCASE",
    "RESERVE",
    "PART",
    "WHOLE",
    "AB",
    "AOO",
    "ZOO",
    "WINTER",
    "SUMMER",
    "CREDIT",
    "ESE",
    "TOTAL",
    "CA",
    "INTERNAL",
    "MID",
    "SGPA",
    "RESULT",
    "SEAT",
    "NO",
    "NAME",
    "CODE",
    "CENTER",
    "EXAMINATION",
    "SEMESTER",
    "GRADE",
    "NOTE",
    "PRINT",
    "BY",
}


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def extract_metadata_and_catalog(first_page_text: str) -> Dict[str, Any]:
    """
    Dynamically extracts university, examination, branch, semester, session,
    max totals (Tot.GrP, Cr., Total Marks), and ALL subject codes/names/credits
    from any DBATU CR Report PDF.
    """
    exam_full = ""
    branch = ""
    semester = ""
    session = ""

    exam_match = re.search(
        r"EXAMINATION\s*:?\s*(.+?)(?=\n[A-Z0-9]{6,16}\s*:)",
        first_page_text,
        re.IGNORECASE | re.DOTALL,
    )
    if exam_match:
        exam_full = _clean_text(exam_match.group(1))

    branch_match = re.search(
            r"^(B\.Tech\s*\((?:[^()]|\([^()]*\))*\)|B\.Pharm\s*\((?:[^()]|\([^()]*\))*\)|M\.Tech\s*\((?:[^()]|\([^()]*\))*\)|.+?)(?=\s+SEMESTER)",
            exam_full,
            re.IGNORECASE,
        )
    if branch_match:
            branch = _clean_text(branch_match.group(1))

    branch_match = re.search(
            r"^(B\.Tech\s*\(.+?\)|B\.Pharm\s*\(.+?\)|M\.Tech\s*\(.+?\)|.+?)(?=\s+SEMESTER)",
            exam_full,
            re.IGNORECASE,
        )
    if branch_match:
            branch = _clean_text(branch_match.group(1))

    sem_match = re.search(
            r"(SEMESTER\s*-\s*\d+|SEMESTER\s+\d+)", exam_full, re.IGNORECASE
        )
    if sem_match:
            semester = _clean_text(sem_match.group(1))

    sess_match = re.search(
            r"((?:Summer|Winter)\s+\d{4}(?:\s*\([^)]+\))?)", exam_full, re.IGNORECASE
        )
    if sess_match:
            session = _clean_text(sess_match.group(1))

    catalog: Dict[str, Dict[str, Any]] = {}
    subject_pattern = re.compile(
        r"\b([A-Z0-9]{6,16})\s*:\s*([A-Z0-9\s\-\&\(\)/,\.]+?)\s*\(\s*Credit\s*:?\s*(\d+(?:\.\d+)?)\s*\)",
        re.IGNORECASE,
    )
    for match in subject_pattern.finditer(first_page_text):
        code = match.group(1).strip().upper()
        if code in {"EXAMINATION", "GRADE", "CREDIT"}:
            continue
        name = _clean_text(match.group(2))
        raw_cred = float(match.group(3))
        credits = int(raw_cred) if raw_cred.is_integer() else raw_cred
        catalog[code] = {
            "subject_code": code,
            "subject_name": name,
            "credits": credits,
        }

    ordered_codes = sorted(catalog.keys())
    ordered_catalog = [catalog[c] for c in ordered_codes]

    max_grp_match = re.search(
        r"Tot\.?\s*GrP\.?\s*-?\s*(\d+(?:\.\d+)?)", first_page_text, re.IGNORECASE
    )
    max_cr_match = re.search(r"\bCr\.?\s*(\d+(?:\.\d+)?)", first_page_text)
    max_marks_match = re.search(
        r"Total\s*Marks\s*\((\d+)\)", first_page_text, re.IGNORECASE
    )

    max_grade_points = (
        float(max_grp_match.group(1))
        if max_grp_match
        else round(sum(s["credits"] * 10 for s in ordered_catalog), 2)
    )
    total_credits = (
        float(max_cr_match.group(1))
        if max_cr_match
        else float(sum(s["credits"] for s in ordered_catalog))
    )
    max_marks = (
        int(max_marks_match.group(1))
        if max_marks_match
        else len(ordered_catalog) * 100
    )

    return {
        "university": "Dr. Babasaheb Ambedkar Technological University",
        "examination": exam_full,
        "branch": branch,
        "semester": semester,
        "session": session,
        "max_grade_points": max_grade_points,
        "total_credits": total_credits,
        "max_marks": max_marks,
        "ordered_codes": ordered_codes,
        "subjects": ordered_catalog,
        "subject_map": catalog,
    }


def _parse_grade_token(token: str) -> Optional[Dict[str, Any]]:
    cleaned = token.strip().strip("()")
    if "/" not in cleaned:
        return None

    grade_match = re.search(r"(EX|AA|AB|BB|BC|CC|CD|DD|DE|EE|FF)", cleaned)
    if not grade_match:
        return None

    grade = grade_match.group(1)
    gp_match = re.match(r"^(\d+(?:\.\d+)?)", cleaned)
    grade_point = float(gp_match.group(1)) if gp_match else 0.0

    after_grade = cleaned[grade_match.end() :]
    earned_match = re.search(r"(\d+(?:\.\d+)?)", after_grade)
    earned_gp = float(earned_match.group(1)) if earned_match else 0.0

    grace_match = re.search(r"\(?G\(?-?\d+\)?-?\)?", cleaned)
    grace = grace_match.group(0) if grace_match else None

    return {
        "grade": grade,
        "grade_point": grade_point,
        "earned_grade_points": earned_gp,
        "grace": grace,
        "raw": cleaned,
    }

def _extract_identity_from_block(
    page: Any,
    y_top: float,
    y_bottom: float,
    identity_right_x: float,
    prn: str,
) -> Tuple[str, str, str]:
    """
    Crops the exact student identity cell (from left margin to the start of Subject 1)
    and extracts the complete multi-line student name, 5-digit institute code, and institute name.
    """
    crop_box = (0, max(0.0, y_top), min(page.width, identity_right_x), min(page.height, y_bottom))
    cropped = page.crop(crop_box)
    raw_cell_text = cropped.extract_text(x_tolerance=2, y_tolerance=3) or ""

    # Remove PRN and normalize whitespace
    text_no_prn = re.sub(rf"\b{re.escape(prn)}\b", " ", raw_cell_text)

    # Extract 5-digit institute code (e.g. '02116')
    institute_code = ""
    code_match = re.search(r"\b(\d{5})\b", text_no_prn)
    if code_match:
        institute_code = code_match.group(1)

    # Split at the institute code / college name boundary so student name stays completely separate
    split_match = re.search(
        r"(?:\b\d{5}\s*-?\s*)?(?:Matoshri|Pratisht|Group\s+of|Institute|School\s+of|Engineering)",
        text_no_prn,
        re.IGNORECASE,
    )
    if split_match:
        name_zone = text_no_prn[: split_match.start()]
        inst_zone = text_no_prn[split_match.start() :]
    else:
        name_zone = text_no_prn
        inst_zone = ""

    # Handle optional gender prefix like (F) or (M)
    gender_prefix = ""
    gm = re.search(r"\(([FM])\)", name_zone)
    if gm:
        gender_prefix = f"({gm.group(1)})"
        name_zone = re.sub(r"\([FM]\)", " ", name_zone)

    # Extract all uppercase alphabetic words in exact reading order
    tokens = re.findall(r"[A-Za-z]+", name_zone)
    name_parts = [
        tok.upper()
        for tok in tokens
        if tok.isupper() and tok.upper() not in NON_NAME_WORDS
    ]

    full_name = " ".join(name_parts)
    if gender_prefix and full_name:
        full_name = f"{gender_prefix} {full_name}"

    if institute_code in INSTITUTE_DIRECTORY:
        institute_name = INSTITUTE_DIRECTORY[institute_code]
    else:
        inst_clean = re.sub(r"^\d{5}\s*-?\s*", "", _clean_text(inst_zone))
        institute_name = inst_clean

    return full_name, institute_code, institute_name

def _calibrate_subject_and_summary_columns(
    words: List[Dict[str, Any]], ordered_codes: List[str]
) -> Tuple[List[Tuple[str, float, float]], float, float]:
    """
    Calibrates exact subject column boundaries by clustering actual grade tokens
    (which appear once per subject per student) and matching them 1-to-1 with ordered_codes.
    """
    status_words = [
        w
        for w in words
        if w["text"].strip() in {"PASS", "FAIL", "COPYCASE"} and w["x0"] > 500
    ]
    result_col_x = min((w["x0"] for w in status_words), default=740.0) - 6.0

    sgpa_headers = [w for w in words if "SGPA" in w["text"] or "Tot.GrP" in w["text"]]
    summary_x_start = (
        min((w["x0"] for w in sgpa_headers), default=result_col_x - 45.0) - 4.0
    )
    if summary_x_start >= result_col_x:
        summary_x_start = result_col_x - 45.0

    # Cluster all grade tokens (e.g. '8.0/AB/24.0') between x=130 and summary_x_start
    grade_words = [
        w
        for w in words
        if 130.0 <= w["x0"] < summary_x_start
        and _parse_grade_token(w["text"]) is not None
    ]

    g_clusters: List[List[float]] = []
    for gw in sorted(grade_words, key=lambda x: x["x0"]):
        cx = (gw["x0"] + gw["x1"]) / 2.0
        placed = False
        for gc in g_clusters:
            if abs(cx - (sum(gc) / len(gc))) < 18.0:
                gc.append(cx)
                placed = True
                break
        if not placed:
            g_clusters.append([cx])

    col_x_centers = [sum(gc) / len(gc) for gc in g_clusters]

    # Fallback to header tokens if grade clustering didn't find all N subjects
    if len(col_x_centers) != len(ordered_codes):
        prefixes = tuple({c[:4] for c in ordered_codes})
        header_words = [
            w
            for w in words
            if w["top"] < 260
            and w["x1"] <= summary_x_start + 5
            and any(w["text"].upper().startswith(p) for p in prefixes)
            and len(w["text"]) >= 6
        ]
        header_words.sort(key=lambda w: (round(w["x0"], 1), w["top"]))
        h_clusters: List[List[float]] = []
        for hw in header_words:
            cx = (hw["x0"] + hw["x1"]) / 2.0
            placed = False
            for hc in h_clusters:
                if abs(cx - (sum(hc) / len(hc))) < 14.0:
                    hc.append(cx)
                    placed = True
                    break
            if not placed:
                h_clusters.append([cx])
        if len(h_clusters) == len(ordered_codes):
            col_x_centers = [sum(hc) / len(hc) for hc in h_clusters]

    if len(col_x_centers) != len(ordered_codes):
        first_subj_x = 145.0
        n_sub = len(ordered_codes)
        step = (summary_x_start - first_subj_x) / max(1, n_sub)
        col_x_centers = [first_subj_x + (i + 0.5) * step for i in range(n_sub)]

    first_left = col_x_centers[0] - 24.0
    columns: List[Tuple[str, float, float]] = []
    for idx, code in enumerate(ordered_codes):
        center = col_x_centers[idx]
        left_b = first_left if idx == 0 else (col_x_centers[idx - 1] + center) / 2.0
        right_b = (
            (center + col_x_centers[idx + 1]) / 2.0
            if idx < len(ordered_codes) - 1
            else summary_x_start
        )
        columns.append((code, left_b, right_b))

    return columns, summary_x_start, result_col_x


def parse_cr_report(pdf_path: Union[str, BinaryIO], target_prn: Optional[str] = None) -> Dict[str, Any]:
    """
    Universal parser for any DBATU Bulk CR Report PDF.
    """
    target_prn_clean = target_prn.strip() if target_prn else None

    with pdfplumber.open(pdf_path) as pdf:
        if not pdf.pages:
            raise ValueError("Uploaded PDF contains no pages.")

        first_page_text = pdf.pages[0].extract_text() or ""
        metadata = extract_metadata_and_catalog(first_page_text)
        if not metadata["ordered_codes"]:
            raise ValueError(
                "Could not detect any DBATU subject definitions in this PDF. Please upload a valid DBATU CR Report PDF."
            )

        subject_map = metadata["subject_map"]
        ordered_codes = metadata["ordered_codes"]
        all_students: Dict[str, Dict[str, Any]] = {}

        for page_num, page in enumerate(pdf.pages, start=1):
            words = page.extract_words(keep_blank_chars=False, use_text_flow=False)
            if not words:
                continue

            page_text = page.extract_text() or ""
            if "EXAMINATION" in page_text and page_num > 1:
                page_meta = extract_metadata_and_catalog(page_text)
                if page_meta["ordered_codes"]:
                    metadata = page_meta
                    subject_map = metadata["subject_map"]
                    ordered_codes = metadata["ordered_codes"]

            subject_columns, summary_x_start, result_col_x = (
                _calibrate_subject_and_summary_columns(words, ordered_codes)
            )

            prn_anchors = [
                w
                for w in words
                if re.fullmatch(r"\d{12,16}", w["text"].strip()) and w["x0"] < 100
            ]
            prn_anchors.sort(key=lambda w: w["top"])

            if not prn_anchors:
                continue

            footer_candidates = [
                w["top"]
                for w in words
                if w["text"].startswith("GRADE:") or w["text"].startswith("Cancel")
            ]
            page_bottom = min(footer_candidates) if footer_candidates else page.height - 30

            for idx, anchor in enumerate(prn_anchors):
                prn = anchor["text"].strip()
                if target_prn_clean and prn != target_prn_clean:
                    continue

                y_top = anchor["top"] - 4.0
                y_bottom = (
                    prn_anchors[idx + 1]["top"] - 2.0
                    if idx + 1 < len(prn_anchors)
                    else page_bottom - 2.0
                )

                block_words = [w for w in words if y_top <= w["top"] < y_bottom]

                identity_right_x = summary_x_start
                student_name, institute_code, institute_name = (
                    _extract_identity_from_block(
                        page, y_top, y_bottom, identity_right_x, prn
                    )
                )

                summary_words = [w for w in block_words if w["x0"] >= summary_x_start]
                summary_words.sort(key=lambda w: (round(w["top"], 1), w["x0"]))
                summary_text = " ".join(w["text"] for w in summary_words)

                result_status = "UNKNOWN"
                if "COPYCASE" in summary_text:
                    result_status = (
                        "COPYCASE (RESERVE)"
                        if "RESERVE" in summary_text
                        else "COPYCASE"
                    )
                elif "PASS" in summary_text:
                    result_status = "PASS"
                elif "FAIL" in summary_text:
                    result_status = "FAIL"

                left_sum = [
                    w
                    for w in summary_words
                    if summary_x_start <= w["x0"] < result_col_x
                ]
                left_sum.sort(key=lambda w: w["top"])
                left_floats = [
                    float(w["text"])
                    for w in left_sum
                    if re.fullmatch(r"\d+\.\d{2}", w["text"].strip())
                ]

                sgpa_val = "-"
                total_grade_points = 0.0
                if result_status == "PASS" and len(left_floats) >= 2:
                    sgpa_val = f"{left_floats[0]:.2f}"
                    total_grade_points = left_floats[1]
                elif len(left_floats) >= 1:
                    total_grade_points = left_floats[-1]

                right_sum = [w for w in summary_words if w["x0"] >= result_col_x]
                right_sum.sort(key=lambda w: w["top"])
                earned_credits = 0.0
                total_marks = 0
                for w in right_sum:
                    txt = w["text"].strip()
                    if re.fullmatch(r"\d+\.\d{2}", txt):
                        earned_credits = float(txt)
                    elif re.fullmatch(r"\d{2,4}", txt):
                        val = int(txt)
                        if val <= metadata["max_marks"]:
                            total_marks = val

                subjects_data: List[Dict[str, Any]] = []
                for subj_code, x_left, x_right in subject_columns:
                    col_words = [
                        w
                        for w in block_words
                        if x_left <= ((w["x0"] + w["x1"]) / 2.0) < x_right
                    ]
                    col_words.sort(key=lambda w: w["top"])

                    grade_info = None
                    session_tag = ""
                    marks_tokens: List[str] = []

                    for w in col_words:
                        txt = w["text"].strip()
                        parsed_g = _parse_grade_token(txt)
                        if parsed_g:
                            grade_info = parsed_g
                            continue
                        if re.match(r"^(Winter|Summer)", txt, re.IGNORECASE):
                            session_tag = txt
                            continue
                        if session_tag and re.match(r"^-?\d{4}$", txt):
                            session_tag = (
                                f"{session_tag} {txt}"
                                .replace(" -", "-")
                                .replace("- ", "-")
                            )
                            continue
                        if txt in {"-", "2024", "2025", "2026", "2027"} and session_tag:
                            session_tag = f"{session_tag}{txt}"
                            continue
                        marks_tokens.append(txt)

                    subject_total_marks = "-"
                    is_carried_forward = False
                    for tok in reversed(marks_tokens):
                        clean_tok = tok.strip("()")
                        if re.fullmatch(r"\d{2,3}", clean_tok) or clean_tok in {
                            "AB",
                            "AOO",
                            "ZOO",
                        }:
                            subject_total_marks = clean_tok
                            is_carried_forward = tok.startswith("(") and tok.endswith(
                                ")"
                            )
                            break

                    meta_subj = subject_map.get(
                        subj_code,
                        {
                            "subject_code": subj_code,
                            "subject_name": subj_code,
                            "credits": 0,
                        },
                    )

                    grade_letter = grade_info["grade"] if grade_info else "-"
                    subj_credits = meta_subj["credits"]
                    earned_subj_credits = (
                        subj_credits if grade_letter not in {"FF", "AB", "-"} else 0
                    )

                    subjects_data.append(
                        {
                            "subject_code": subj_code,
                            "subject_name": meta_subj["subject_name"],
                            "credits": subj_credits,
                            "earned_credits": earned_subj_credits,
                            "total_marks": subject_total_marks,
                            "carried_forward": is_carried_forward,
                            "grade": grade_letter,
                            "grade_point": (
                                grade_info["grade_point"] if grade_info else 0.0
                            ),
                            "earned_grade_points": (
                                grade_info["earned_grade_points"] if grade_info else 0.0
                            ),
                            "grace": grade_info["grace"] if grade_info else None,
                            "exam_session": session_tag or metadata["session"],
                        }
                    )

                student_record = {
                    "prn": prn,
                    "student_name": student_name,
                    "institute_code": institute_code,
                    "institute_name": institute_name,
                    "branch": metadata["branch"],
                    "semester": metadata["semester"],
                    "session": metadata["session"],
                    "examination": metadata["examination"],
                    "page": page_num,
                    "result": result_status,
                    "sgpa": sgpa_val,
                    "total_grade_points": total_grade_points,
                    "max_grade_points": metadata["max_grade_points"],
                    "earned_credits": earned_credits,
                    "total_credits": metadata["total_credits"],
                    "total_marks": total_marks,
                    "max_marks": metadata["max_marks"],
                    "subjects": subjects_data,
                }

                all_students[prn] = student_record

                if target_prn_clean:
                    return {
                        "metadata": {
                            "university": metadata["university"],
                            "examination": metadata["examination"],
                            "branch": metadata["branch"],
                            "semester": metadata["semester"],
                            "session": metadata["session"],
                            "subjects": metadata["subjects"],
                        },
                        "student": student_record,
                    }

        if target_prn_clean:
            raise ValueError(
                f"PRN / Seat No. '{target_prn_clean}' was not found in the uploaded CR Report PDF."
            )

        return {
            "metadata": {
                "university": metadata["university"],
                "examination": metadata["examination"],
                "branch": metadata["branch"],
                "semester": metadata["semester"],
                "session": metadata["session"],
                "subjects": metadata["subjects"],
            },
            "total_students_parsed": len(all_students),
            "students": all_students,
        }


if __name__ == "__main__":
    import json
    import sys

    pdf_file = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "B.Tech (CSE (AI and ML))_1(JUNE_2026) - CR Report.pdf"
    )
    prns_to_test = (
        sys.argv[2:]
        if len(sys.argv) > 2
        else ["24021161911009", "24021161911010", "2502116111911002"]
    )

    full_data = parse_cr_report(pdf_file)
    print("=== METADATA ===")
    print(json.dumps(full_data["metadata"], indent=2))
    print(f"\nTotal students parsed: {full_data['total_students_parsed']}\n")

    for test_prn in prns_to_test:
        print(f"=== TEST PRN: {test_prn} ===")
        res = parse_cr_report(pdf_file, target_prn=test_prn)
        print(json.dumps(res["student"], indent=2))