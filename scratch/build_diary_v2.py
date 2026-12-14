"""
Rebuild SmartLPG Mini Project Diary:
- Weeks 1-6: keep untouched (Weeks 1-6 already filled in by guide)
- Weeks 7-13: Replace work-done content with 3 short points, leave Remarks empty, leave signatures empty
- Review 1 Approval Form: leave all content empty
"""
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
import copy

doc = Document('2_Mini_Project_Diary_Front_Page.docx')

# ============================================================
# Define the new short 3-point entries for each week
# Table indices: week_header_table, work_done_table, approval_table, remarks_table, sig_table
# Pattern per week: N*5 tables starting from table 5 (Week 1)
# Week 1: Tables 5,6,7,8,9
# Week 2: Tables 10,11,12,13,14
# ...
# Week 7: Tables 35,36,37,38,39
# Week 8: Tables 40,41,42,43,44
# ...
# Week 13: Tables 65,66,67,68,69

WEEK_ENTRIES = {
    7: (
        "12 / 10 / 2026", "17 / 10 / 2026",
        "1. Appeared for 1st Internal Assessment (12–15 Oct); project work was planned and scheduled around exam timetable.\n"
        "2. Developed the Flask REST API backend (app.py and ml_engine.py) with /api/predict and /api/review-milestone endpoints.\n"
        "3. Integrated the trained Scikit-Learn Random Forest model into the backend using joblib serialization and tested API responses locally."
    ),
    8: (
        "19 / 10 / 2026", "24 / 10 / 2026",
        "1. Built the responsive glassmorphic web dashboard using HTML5, CSS3, and Vanilla JavaScript with demographic input sliders.\n"
        "2. Implemented an interactive SVG radial cylinder gauge displaying gas weight, percentage, and estimated days-to-empty in real time.\n"
        "3. Connected the frontend to the Flask backend via fetch() API calls and displayed the ML prediction output on the dashboard."
    ),
    9: (
        "26 / 10 / 2026", "31 / 10 / 2026",
        "1. Embedded a 'Review 1 Scope' modal clearly demarcating the 40% completed baseline versus the 60% planned Phase 2 roadmap.\n"
        "2. Set up the standalone prototype launcher (start_prototype.py) for running the demo independently on port 5001.\n"
        "3. Tagged the Review 1 baseline commit in the project repository and prepared the working prototype for demonstration."
    ),
    10: (
        "02 / 11 / 2026", "07 / 11 / 2026",
        "1. Created generate_flowchart.py to render a high-resolution system architecture and phased milestone flowchart image.\n"
        "2. Documented two empirical validation scenarios (Scenario A: family of 4 and Scenario B: family of 6) to verify burn-rate accuracy.\n"
        "3. Reviewed and finalized project documentation, ensuring all Phase 1 deliverables were clearly recorded."
    ),
    11: (
        "09 / 11 / 2026", "14 / 11 / 2026",
        "1. Developed generate_review1_ppt.py using python-pptx to auto-generate the official 11-slide Review 1 presentation.\n"
        "2. Slides strictly followed the department template including Title, Objectives, Abstract, Requirement Specification, Design, Methodology, and Results.\n"
        "3. Reviewed all slide content with the project guide and incorporated feedback to finalize the presentation."
    ),
    12: (
        "16 / 11 / 2026", "21 / 11 / 2026",
        "1. Finalized the 2-person presentation script dividing speaking roles between Mohammed Huzaifa Khan and Mohammad Aftab Ahmed.\n"
        "2. Conducted mock dry-run rehearsals of the live software prototype on http://127.0.0.1:5001 to ensure demo readiness.\n"
        "3. Verified all slides, demo scenarios, and presentation flow; received final approval from the guide after a mock session."
    ),
    13: (
        "23 / 11 / 2026", "28 / 11 / 2026",
        "1. Successfully appeared for Mini Project Review 1 before the departmental evaluation committee on 28 Nov 2026.\n"
        "2. Delivered the 11-slide presentation and conducted a live interactive software prototype demonstration.\n"
        "3. Received confirmation of 40% implementation milestone completion and approval to proceed with Phase 2 development."
    ),
}

def set_cell_text(cell, text, bold=False, font_size=None):
    """Clear a cell and set new text, preserving paragraph formatting."""
    for para in cell.paragraphs:
        for run in para.runs:
            run.text = ''
    if cell.paragraphs:
        para = cell.paragraphs[0]
        run = para.add_run(text)
        if bold:
            run.bold = True
        if font_size:
            run.font.size = font_size
    else:
        para = cell.add_paragraph(text)

def clear_cell(cell):
    """Clear all text from a cell."""
    for para in cell.paragraphs:
        for run in para.runs:
            run.text = ''
        para.clear()

# Process weeks 7–13
for week_num, (date_from, date_to, progress_text) in WEEK_ENTRIES.items():
    # Table offsets: Week 1 starts at table 5; each week has 5 tables
    # Week N starts at table 5 + (N-1)*5
    base = 5 + (week_num - 1) * 5

    # Table base: week header (already set)
    # Table base+1: work done content
    work_table = doc.tables[base + 1]
    cell = work_table.rows[0].cells[0]
    # Replace entire cell text
    for para in cell.paragraphs:
        para.clear()
    if cell.paragraphs:
        # Use existing paragraph and add text with line breaks
        para = cell.paragraphs[0]
        lines = progress_text.split('\n')
        for li, line in enumerate(lines):
            if li == 0:
                run = para.add_run(line)
            else:
                run = para.add_run('\n' + line)
    else:
        cell.add_paragraph(progress_text)

    # Table base+2: approval checkboxes — leave as-is (keep the ☐ unchecked format)
    # Actually user wants these empty too, let's just clear the checkboxes to unchecked
    approval_table = doc.tables[base + 2]
    for row in approval_table.rows:
        for c in row.cells:
            txt = c.text.strip()
            if txt in ['☑ Approved', '☑ Approved with changes', '☑ Not approved']:
                set_cell_text(c, '☐ ' + txt[2:])  # Uncheck any checked box

    # Table base+3: remarks — clear it
    remarks_table = doc.tables[base + 3]
    for row in remarks_table.rows:
        for c in row.cells:
            for para in c.paragraphs:
                para.clear()

    # Table base+4: signatures — keep "Signature of Project Guide" / "Signature of HOD" labels
    # but clear any date cells or existing dates
    sig_table = doc.tables[base + 4]
    for row in sig_table.rows:
        for c in row.cells:
            txt = c.text.strip()
            if txt.startswith('Date:'):
                for para in c.paragraphs:
                    para.clear()

# ============================================================
# Review 1 Approval Form: Tables 70, 71, 72, 73
# Table 70: summary text — clear it
t70 = doc.tables[70]
for row in t70.rows:
    for c in row.cells:
        for para in c.paragraphs:
            para.clear()

# Table 71: checklist table — keep structure, clear Done and Guide Initial columns
t71 = doc.tables[71]
for row_idx, row in enumerate(t71.rows):
    if row_idx == 0:
        continue  # Keep header row
    cells = row.cells
    if len(cells) >= 4:
        # col 2 = Done (Y/N), col 3 = Guide Initial — clear them
        for para in cells[2].paragraphs:
            para.clear()
        for para in cells[3].paragraphs:
            para.clear()

# Table 72: approval checkboxes — uncheck all
t72 = doc.tables[72]
for row in t72.rows:
    for c in row.cells:
        txt = c.text.strip()
        if '☑' in txt:
            new_txt = txt.replace('☑', '☐')
            for para in c.paragraphs:
                para.clear()
            if c.paragraphs:
                c.paragraphs[0].add_run(new_txt)

# Table 73: remarks, signatures — clear all text
t73 = doc.tables[73]
for row in t73.rows:
    for c in row.cells:
        for para in c.paragraphs:
            para.clear()

doc.save('SmartLPG_Mini_Project_Diary_v2.docx')
print("Done. Saved as SmartLPG_Mini_Project_Diary_v2.docx")
