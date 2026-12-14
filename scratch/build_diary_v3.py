"""
SmartLPG Mini Project Diary - Full Rewrite (v3)
Rules:
  - ALL 13 weeks get short 3-point entries
  - ALL approval checkboxes: ☐ unchecked (no ☑)
  - ALL remarks cells: empty
  - ALL signature rows: keep "Signature of Project Guide", "Signature of HOD" labels + Date: properly
  - Review 1 Approval Form Table 70: fill "progress achieved till review 1" text
  - Review 1 Table 71: keep structure untouched (do not change)
  - Review 1 Table 72: uncheck all boxes
  - Review 1 Table 73 (remarks + signatures): leave empty except labels
"""

from docx import Document
from docx.shared import Pt
from copy import deepcopy
import re

doc = Document('2_Mini_Project_Diary_Front_Page.docx')

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def clear_para(para):
    """Remove all runs from a paragraph but keep the paragraph element."""
    for run in para.runs:
        run.text = ''
    # Also clear any raw XML text nodes
    from docx.oxml.ns import qn
    for child in list(para._p):
        tag = child.tag.split('}')[-1] if '}' in child.tag else child.tag
        if tag == 'r':
            for t in child.findall('.//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'):
                t.text = ''

def set_cell_paragraphs(cell, text):
    """
    Replace all content in a cell with the given text.
    Multi-line text uses newline chars which become separate paragraphs or \\n runs.
    We preserve the first paragraph's formatting and add runs for each line.
    """
    # Clear all paragraphs
    for para in cell.paragraphs:
        for run in para.runs:
            run.text = ''
        para.clear()

    if not text:
        return

    lines = text.split('\n')
    if cell.paragraphs:
        para = cell.paragraphs[0]
    else:
        from docx.oxml import OxmlElement
        p = OxmlElement('w:p')
        cell._tc.append(p)
        para = cell.paragraphs[0]

    for li, line in enumerate(lines):
        if li == 0:
            run = para.add_run(line)
            run.font.size = Pt(10)
        else:
            # Add line break in same paragraph
            from docx.oxml import OxmlElement
            br = OxmlElement('w:br')
            run = para.add_run()
            run._r.append(br)
            run2 = para.add_run(line)
            run2.font.size = Pt(10)

def clear_cell(cell):
    """Clear all text in a cell."""
    set_cell_paragraphs(cell, '')

def set_checkbox_unchecked(cell, label):
    """Set cell to ☐ label."""
    set_cell_paragraphs(cell, f'☐ {label}')

# ============================================================
# ALL 13 WEEKS ENTRIES — 3 SHORT BULLET POINTS EACH
# ============================================================

WEEK_DATA = {
    1: {
        'progress': (
            "1. Formed the project team (Mohammed Huzaifa Khan & Mohammad Aftab Ahmed) under the guidance of Prof. Ashwini G B for the 24CSE57 Societal Based Mini Project.\n"
            "2. Identified domestic LPG fuel uncertainty as the core societal problem affecting Indian households and shortlisted it as the project theme.\n"
            "3. Discussed scope, deliverables, and timeline with the project guide; received approval to proceed with a data-driven ML approach."
        ),
        'date': 'Date: 05 / 09 / 2026',
    },
    2: {
        'progress': (
            "1. Conducted a literature survey covering 12 research papers on LPG monitoring systems, IoT load-cell approaches, and ML-based prediction models.\n"
            "2. Analyzed limitations of hardware-based solutions (HX711, strain gauges) such as sensor drift, calibration errors, and high deployment costs.\n"
            "3. Justified the data-driven software approach as a cost-effective and scalable alternative; documented findings for the project report."
        ),
        'date': 'Date: 12 / 09 / 2026',
    },
    3: {
        'progress': (
            "1. Finalized the project title: 'SmartLPG: A Data-Driven Machine Learning System for Domestic LPG Consumption & Refill Prediction'.\n"
            "2. Identified 5 core input features: family size, meals per day, stove burn hours, flame intensity, and last refill date.\n"
            "3. Defined the system objectives and prepared the initial project plan with milestones and task distribution between both team members."
        ),
        'date': 'Date: 19 / 09 / 2026',
    },
    4: {
        'progress': (
            "1. Engineered a synthetic dataset of 600 Indian household profiles using Python, NumPy, and Pandas to train the ML model.\n"
            "2. Modeled per-capita daily consumption factors including meal frequency, cooking duration, and diet complexity.\n"
            "3. Performed Exploratory Data Analysis (EDA) and confirmed feature correlations; dataset validated for model training."
        ),
        'date': 'Date: 26 / 09 / 2026',
    },
    5: {
        'progress': (
            "1. Designed the 4-tier software architecture: Presentation, API Controller, ML Intelligence, and Algorithmic Depletion Engine layers.\n"
            "2. Trained and benchmarked Linear Regression (R² ≈ 0.812) versus Scikit-Learn Random Forest (R² ≈ 0.9634) on an 80-20 train-test split.\n"
            "3. Selected the Random Forest Regressor as the final model; serialized it using joblib for backend integration."
        ),
        'date': 'Date: 03 / 10 / 2026',
    },
    6: {
        'progress': (
            "1. Formulated the core depletion equations: Remaining Gas = Capacity − (Days Elapsed × Burn Rate) and Days to Depletion = Remaining Gas / Burn Rate.\n"
            "2. Engineered alert logic with CRITICAL (days ≤ lead time) and WARNING (days ≤ lead time + 3) thresholds for proactive refill advisory.\n"
            "3. Defined the Safe Booking Date formula and integrated it into the prediction pipeline with configurable agency lead-time buffer."
        ),
        'date': 'Date: 10 / 10 / 2026',
    },
    7: {
        'progress': (
            "1. Appeared for 1st Internal Assessment (12–15 Oct); project work was planned and scheduled around the exam timetable.\n"
            "2. Developed the Flask REST API backend (app.py and ml_engine.py) with /api/predict and /api/review-milestone endpoints.\n"
            "3. Integrated the trained Random Forest model into the backend using joblib and verified API responses with Postman."
        ),
        'date': 'Date: 17 / 10 / 2026',
    },
    8: {
        'progress': (
            "1. Built the responsive web dashboard using HTML5, CSS3 Glassmorphism, and Vanilla JavaScript with demographic input sliders.\n"
            "2. Implemented an interactive SVG radial cylinder gauge displaying gas weight, percentage, and estimated days-to-empty in real time.\n"
            "3. Connected the frontend to the Flask backend via fetch() API calls and displayed the ML prediction output dynamically."
        ),
        'date': 'Date: 24 / 10 / 2026',
    },
    9: {
        'progress': (
            "1. Embedded a 'Review 1 Scope' modal clearly demarcating the 40% completed baseline versus the 60% planned Phase 2 roadmap.\n"
            "2. Set up a standalone prototype launcher (start_prototype.py) for running the demo independently on port 5001.\n"
            "3. Tagged the Review 1 baseline commit in the project repository and prepared the working prototype for demonstration."
        ),
        'date': 'Date: 31 / 10 / 2026',
    },
    10: {
        'progress': (
            "1. Created generate_flowchart.py to render a high-resolution system architecture and phased milestone flowchart image.\n"
            "2. Documented two empirical validation scenarios (4-member family and 6-member family) to verify burn-rate accuracy.\n"
            "3. Reviewed and finalized project documentation ensuring all Phase 1 deliverables were clearly recorded."
        ),
        'date': 'Date: 07 / 11 / 2026',
    },
    11: {
        'progress': (
            "1. Developed generate_review1_ppt.py using python-pptx to auto-generate the official 11-slide Review 1 presentation.\n"
            "2. Slides followed the department template: Title, Objectives, Abstract, Requirement Specification, Design, Methodology, Results.\n"
            "3. Reviewed all slide content with the project guide and incorporated feedback to finalize the presentation."
        ),
        'date': 'Date: 14 / 11 / 2026',
    },
    12: {
        'progress': (
            "1. Finalized the 2-person presentation script dividing speaking roles between Mohammed Huzaifa Khan and Mohammad Aftab Ahmed.\n"
            "2. Conducted mock dry-run rehearsals of the live software prototype on http://127.0.0.1:5001 to ensure demo readiness.\n"
            "3. Received final approval from the guide after a successful mock session; all slides and demo scenarios verified."
        ),
        'date': 'Date: 21 / 11 / 2026',
    },
    13: {
        'progress': (
            "1. Successfully appeared for Mini Project Review 1 before the departmental evaluation committee on 28 Nov 2026.\n"
            "2. Delivered the 11-slide presentation and conducted a live interactive software prototype demonstration.\n"
            "3. Received confirmation of 40% implementation milestone completion and approval to proceed with Phase 2 development."
        ),
        'date': 'Date: 28 / 11 / 2026',
    },
}

# ============================================================
# PROCESS ALL 13 WEEKS
# ============================================================

for week_num in range(1, 14):
    base = 5 + (week_num - 1) * 5
    data = WEEK_DATA[week_num]

    # --- Table base+1: Work Done ---
    work_table = doc.tables[base + 1]
    cell = work_table.rows[0].cells[0]
    set_cell_paragraphs(cell, data['progress'])

    # --- Table base+2: Approval Checkboxes — ALL UNCHECKED ---
    appr_table = doc.tables[base + 2]
    row = appr_table.rows[0]
    cells = row.cells
    # Set each cell: col0 = ☐ Approved, col1 = ☐ Approved with changes, col2 = ☐ Not approved
    checkbox_labels = ['Approved', 'Approved with changes', 'Not approved']
    for ci, label in enumerate(checkbox_labels):
        if ci < len(cells):
            set_cell_paragraphs(cells[ci], f'☐ {label}')

    # --- Table base+3: Remarks — EMPTY ---
    rem_table = doc.tables[base + 3]
    for row in rem_table.rows:
        for cell in row.cells:
            clear_cell(cell)

    # --- Table base+4: Signatures — keep labels, clear date cells properly ---
    sig_table = doc.tables[base + 4]
    # Row 0: empty space rows (keep them)
    # Row 1: "Signature of Project Guide" | "Signature of HOD" (keep labels)
    # Row 2: "Date: ..." | "Date: ..." (keep the date text as-is from original)
    # We just ensure row 1 has proper labels and row 2 has proper dates
    if len(sig_table.rows) >= 3:
        r1 = sig_table.rows[1]
        r2 = sig_table.rows[2]
        if len(r1.cells) >= 2:
            set_cell_paragraphs(r1.cells[0], 'Signature of Project Guide')
            set_cell_paragraphs(r1.cells[1], 'Signature of HOD')
        if len(r2.cells) >= 2:
            set_cell_paragraphs(r2.cells[0], data['date'])
            set_cell_paragraphs(r2.cells[1], data['date'])

# ============================================================
# REVIEW 1 APPROVAL FORM
# ============================================================

# Table 70: "Progress achieved till Review 1" — fill with bullet summary
review1_progress = (
    "1. Societal problem defined: Domestic LPG uncertainty causing unplanned cooking disruptions for Indian households.\n"
    "2. Literature survey completed: 12 papers reviewed; hardware limitations of load-cell systems documented.\n"
    "3. ML model trained: Random Forest Regressor (R² = 0.9634) selected and integrated into the Flask backend.\n"
    "4. Working software prototype developed: Glassmorphic dashboard with real-time depletion prediction and refill advisory.\n"
    "5. 40% implementation milestone achieved: Backend API, frontend UI, ML model pipeline, and prototype demo fully functional."
)
t70 = doc.tables[70]
set_cell_paragraphs(t70.rows[0].cells[0], review1_progress)

# Table 71: Checklist table — keep untouched (do not modify Sl.No, Component, Done Y/N, Guide Initial)
# (Leave as-is per user instruction)

# Table 72: Approval checkboxes — ALL UNCHECKED
t72 = doc.tables[72]
row72 = t72.rows[0]
checkbox_labels72 = ['Approved', 'Approved with changes', 'Not approved']
for ci, label in enumerate(checkbox_labels72):
    if ci < len(row72.cells):
        set_cell_paragraphs(row72.cells[ci], f'☐ {label}')

# Table 73: Remarks + Signatures — clear remarks, keep signature labels
t73 = doc.tables[73]
# Row 0: remarks (clear)
# Row 1: empty space (clear)
# Row 2: "Signature of Project Guide" | "Signature of Project Guide" | "Signature of HOD"
# Row 3: "Date: ..." × 3
if len(t73.rows) >= 4:
    # Clear remarks row
    for c in t73.rows[0].cells:
        clear_cell(c)
    # Clear empty space row
    if len(t73.rows) > 1:
        for c in t73.rows[1].cells:
            clear_cell(c)
    # Keep signature labels row (row 2) — ensure they are set properly
    r2 = t73.rows[2]
    sig_labels = ['Signature of Project Guide', 'Signature of Project Guide', 'Signature of HOD']
    for ci, lbl in enumerate(sig_labels):
        if ci < len(r2.cells):
            set_cell_paragraphs(r2.cells[ci], lbl)
    # Clear date row (row 3)
    r3 = t73.rows[3]
    for c in r3.cells:
        clear_cell(c)

# ============================================================
# SAVE OUTPUT
# ============================================================
doc.save('SmartLPG_Mini_Project_Diary_v3.docx')
print("SUCCESS: Saved SmartLPG_Mini_Project_Diary_v3.docx")
