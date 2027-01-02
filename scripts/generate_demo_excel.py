"""
Generate a comprehensive, realistic, multi-sheet Excel dataset for SmartFace demos:
    sample_data/smartface_full_demo_dataset.xlsx

Sheets created:
    1. AcademicYears       (2 academic years)
    2. Teachers            (6 faculty accounts with default demo passwords documented)
    3. Classrooms          (4 classes across BCA & BBA)
    4. Subjects            (12 subjects assigned to teachers & classrooms)
    5. Students            (60 students, exact columns compatible with UI Excel import)
    6. AttendanceRecords   (~1,400+ Present/Late/Absent/Excused entries over last 21 days)

Usage:
    python scripts/generate_demo_excel.py
"""
from datetime import date, time, timedelta
from pathlib import Path
import random

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "sample_data"
OUT_DIR.mkdir(parents=True, exist_ok=True)

NAVY_FILL = PatternFill(start_color="0F2B5B", end_color="0F2B5B", fill_type="solid")
ALT_FILL = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
GREEN_FONT = Font(color="15803D", bold=True)
RED_FONT = Font(color="B91C1C", bold=True)
AMBER_FONT = Font(color="B45309", bold=True)


def style_sheet(ws, status_col=None):
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = NAVY_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 24
    ws.freeze_panes = "A2"

    for row_idx in range(2, ws.max_row + 1):
        if row_idx % 2 == 0:
            for c in ws[row_idx]:
                c.fill = ALT_FILL
        if status_col:
            sc = ws.cell(row=row_idx, column=status_col)
            val = str(sc.value or "").upper()
            if val == "PRESENT":
                sc.font = GREEN_FONT
            elif val == "ABSENT":
                sc.font = RED_FONT
            elif val in ("LATE", "EXCUSED"):
                sc.font = AMBER_FONT

    for col_idx, col in enumerate(ws.columns, start=1):
        width = max((len(str(c.value or "")) for c in list(col)[:200]), default=10) + 4
        ws.column_dimensions[get_column_letter(col_idx)].width = min(width, 34)


def main():
    rng = random.Random(2027)
    today = date.today()

    academic_years = [
        ["2025-2026", "2025-06-01", "2026-05-31", False, True],
        ["2026-2027", "2026-06-01", "2027-05-31", True, True],
    ]

    teachers = [
        ["EMP-101", "Dr. Anita Rao",         "anita.rao@college.edu",       "9845011101", "Computer Applications", "Associate Professor", "2019-07-01", "anita_rao"],
        ["EMP-102", "Prof. Suresh Nair",     "suresh.nair@college.edu",     "9845011102", "Computer Applications", "Assistant Professor", "2020-08-15", "suresh_nair"],
        ["EMP-103", "Prof. Kavita Kulkarni", "kavita.kulkarni@college.edu", "9845011103", "Computer Applications", "Assistant Professor", "2021-01-10", "kavita_k"],
        ["EMP-104", "Dr. Rajesh Menon",      "rajesh.menon@college.edu",    "9845011104", "Computer Applications", "Professor",           "2017-06-20", "rajesh_menon"],
        ["EMP-105", "Prof. Meenakshi Iyer",  "meenakshi.iyer@college.edu",  "9845011105", "Business Administration", "Associate Professor", "2018-09-01", "meenakshi_i"],
        ["EMP-106", "Prof. Arvind Desai",    "arvind.desai@college.edu",    "9845011106", "Business Administration", "Assistant Professor", "2022-07-12", "arvind_desai"],
    ]

    classrooms = [
        ["BCA Semester 6 - A", "BCA-6A", "Computer Applications",   6, "A", "2026-2027", "EMP-101"],
        ["BCA Semester 6 - B", "BCA-6B", "Computer Applications",   6, "B", "2026-2027", "EMP-102"],
        ["BCA Semester 4 - A", "BCA-4A", "Computer Applications",   4, "A", "2026-2027", "EMP-103"],
        ["BBA Semester 6 - A", "BBA-6A", "Business Administration", 6, "A", "2026-2027", "EMP-105"],
    ]

    subjects = [
        ["BCA601", "Artificial Intelligence",     "BCA-6A", "EMP-101", 4],
        ["BCA602", "Web Technologies",            "BCA-6A", "EMP-102", 4],
        ["BCA603", "Cloud Computing",             "BCA-6A", "EMP-104", 3],
        ["BCA611", "Artificial Intelligence",     "BCA-6B", "EMP-101", 4],
        ["BCA612", "Software Engineering",        "BCA-6B", "EMP-103", 4],
        ["BCA613", "Cyber Security",              "BCA-6B", "EMP-104", 3],
        ["BCA401", "Data Structures & Algorithms","BCA-4A", "EMP-102", 4],
        ["BCA402", "Database Management Systems", "BCA-4A", "EMP-103", 4],
        ["BCA403", "Python Programming",          "BCA-4A", "EMP-101", 4],
        ["BBA601", "Financial Management",        "BBA-6A", "EMP-105", 4],
        ["BBA602", "Business Analytics",          "BBA-6A", "EMP-106", 4],
        ["BBA603", "Digital Marketing",           "BBA-6A", "EMP-105", 3],
    ]

    bca6a_names = [
        "Aarav Sharma", "Diya Nair", "Rohan Verma", "Sneha Joshi", "Karan Patel",
        "Meera Iyer", "Vikram Rao", "Ananya Kulkarni", "Siddharth Menon", "Priya Deshmukh",
        "Aditya Gowda", "Neha Reddy", "Rahul Hegde", "Kavya Bhat", "Arjun Shetty",
    ]
    bca6b_names = [
        "Ishaan Gupta", "Tanvi Joshi", "Nikhil Kulkarni", "Pooja Kamat", "Manish Desai",
        "Riya Banerjee", "Deepak Kumar", "Shruti Pawar", "Varun Nair", "Aishwarya Rao",
        "Harshil Mehta", "Sanya Kapoor", "Pranav Patil", "Divya Menon", "Akash Joshi",
    ]
    bca4a_names = [
        "Kiran Nayak", "Shreya Shenoy", "Abhishek Gowda", "Bhavana Rao", "Chetan Kulkarni",
        "Damini Shetty", "Eshaan Verma", "Falguni Desai", "Gaurav Joshi", "Harini Iyer",
        "Indira Nair", "Jayesh Patel", "Komal Sharma", "Lokesh Reddy", "Maya Bhat",
    ]
    bba6a_names = [
        "Nitin Malhotra", "Oviya Krishnan", "Pankaj Tiwari", "Qasim Ali", "Rashmi Hegde",
        "Sahil Verma", "Tejaswini Rao", "Uday Kumar", "Vaishnavi Joshi", "Yashwant Patil",
        "Zoya Khan", "Aryan Deshmukh", "Bhumi Nair", "Chirag Shetty", "Esha Kulkarni",
    ]

    students = []
    # Match existing student_id scheme for BCA-6A & BCA-6B first 10 so re-import stays clean
    def make_email(full_name, sid):
        slug = full_name.lower().replace(" ", ".")
        return f"{slug}.{sid[-3:]}@college.edu"

    def add_class_students(prefix_id, start_num, names, cls_code, dept, phone_base):
        for i, name in enumerate(names, start=1):
            sid = f"{prefix_id}{start_num + i - 1:03d}"
            roll = f"{i:02d}"
            email = make_email(name, sid)
            phone = f"{phone_base + i}"
            students.append([sid, name, roll, email, phone, cls_code, dept])

    add_class_students("STU2026", 1,   bca6a_names, "BCA-6A", "Computer Applications",   9876543200)
    add_class_students("STU2026", 101, bca6b_names, "BCA-6B", "Computer Applications",   9876543300)
    add_class_students("STU2026", 201, bca4a_names, "BCA-4A", "Computer Applications",   9876543400)
    add_class_students("STU2026", 301, bba6a_names, "BBA-6A", "Business Administration", 9876543500)

    # Generate realistic attendance records over the past 20 weekdays (including today if weekday)
    weekdays = []
    d = today
    while len(weekdays) < 16:
        if d.weekday() < 5:  # Mon–Fri
            weekdays.append(d)
        d -= timedelta(days=1)
    weekdays.reverse()

    # Assign each student a realistic base attendance rate:
    # ~75% good (85–97%), ~15% borderline (70–82%), ~10% low attendance (45–65%)
    student_rate = {}
    for idx, st in enumerate(students):
        sid = st[0]
        if idx % 10 == 4:
            student_rate[sid] = rng.uniform(0.45, 0.65)  # Low attendance alert demo!
        elif idx % 7 == 2:
            student_rate[sid] = rng.uniform(0.70, 0.80)
        else:
            student_rate[sid] = rng.uniform(0.84, 0.97)

    # Class -> list of (subject_code, start_time_str)
    class_subjects = {}
    for sub in subjects:
        class_subjects.setdefault(sub[2], []).append((sub[0], sub[3]))

    students_by_class = {}
    for st in students:
        students_by_class.setdefault(st[5], []).append(st)

    attendance_rows = []
    slot_times = ["09:00", "10:15", "11:30"]
    for day in weekdays:
        for cls_code, sub_list in class_subjects.items():
            # Pick 1–2 classes per day to keep dataset crisp & ~1,400–1,800 rows
            for s_idx, (sub_code, teacher_emp) in enumerate(sub_list[:2]):
                st_time = slot_times[s_idx % len(slot_times)]
                for st in students_by_class[cls_code]:
                    sid, sname, roll = st[0], st[1], st[2]
                    prob = student_rate[sid]
                    r = rng.random()
                    if r < prob:
                        status = "PRESENT"
                        method = "FACE" if rng.random() < 0.78 else "MANUAL"
                        score = round(rng.uniform(0.41, 0.78), 3) if method == "FACE" else ""
                        remarks = "Verified via SFace" if method == "FACE" else "Manual roll call"
                    elif r < prob + 0.05:
                        status = "LATE"
                        method = "FACE"
                        score = round(rng.uniform(0.38, 0.65), 3)
                        remarks = "Arrived 10 mins late"
                    elif r < prob + 0.08:
                        status = "EXCUSED"
                        method = "MANUAL"
                        score = ""
                        remarks = "Medical/college event leave"
                    else:
                        status = "ABSENT"
                        method = "MANUAL"
                        score = ""
                        remarks = "Marked absent upon session close"
                    attendance_rows.append([
                        day.isoformat(), st_time, cls_code, sub_code, teacher_emp,
                        sid, roll, sname, status, method, score, remarks,
                    ])

    # Build master multi-sheet workbook
    wb = Workbook()

    ws_y = wb.active
    ws_y.title = "AcademicYears"
    ws_y.append(["name", "start_date", "end_date", "is_current", "is_active"])
    for r in academic_years:
        ws_y.append(r)
    style_sheet(ws_y)

    ws_t = wb.create_sheet("Teachers")
    ws_t.append(["employee_id", "full_name", "email", "phone_number", "department", "designation", "joining_date", "username"])
    for r in teachers:
        ws_t.append(r)
    style_sheet(ws_t)

    ws_c = wb.create_sheet("Classrooms")
    ws_c.append(["name", "code", "department", "semester", "section", "academic_year", "class_teacher_emp_id"])
    for r in classrooms:
        ws_c.append(r)
    style_sheet(ws_c)

    ws_sub = wb.create_sheet("Subjects")
    ws_sub.append(["code", "name", "classroom_code", "teacher_emp_id", "credits"])
    for r in subjects:
        ws_sub.append(r)
    style_sheet(ws_sub)

    ws_st = wb.create_sheet("Students")
    ws_st.append(["student_id", "full_name", "roll_number", "email", "phone_number", "classroom_code", "department"])
    for r in students:
        ws_st.append(r)
    style_sheet(ws_st)

    ws_att = wb.create_sheet("AttendanceRecords")
    ws_att.append([
        "session_date", "start_time", "classroom_code", "subject_code", "teacher_emp_id",
        "student_id", "roll_number", "full_name", "status", "recognition_method",
        "recognition_score", "remarks",
    ])
    for r in attendance_rows:
        ws_att.append(r)
    style_sheet(ws_att, status_col=9)

    master_path = OUT_DIR / "smartface_full_demo_dataset.xlsx"
    wb.save(master_path)

    # Also save a standalone Students-only Excel compatible with the UI Import button
    wb_s = Workbook()
    ws_only = wb_s.active
    ws_only.title = "Students"
    ws_only.append(["student_id", "full_name", "roll_number", "email", "phone_number", "classroom_code", "department"])
    for r in students:
        ws_only.append(r)
    style_sheet(ws_only)
    students_only_path = OUT_DIR / "demo_students_all_60.xlsx"
    wb_s.save(students_only_path)

    present_n = sum(1 for r in attendance_rows if r[8] == "PRESENT")
    late_n = sum(1 for r in attendance_rows if r[8] == "LATE")
    absent_n = sum(1 for r in attendance_rows if r[8] == "ABSENT")
    excused_n = sum(1 for r in attendance_rows if r[8] == "EXCUSED")

    print(f"Created: {master_path}")
    print(f"Created: {students_only_path}")
    print(f"  Academic Years : {len(academic_years)}")
    print(f"  Teachers       : {len(teachers)}")
    print(f"  Classrooms     : {len(classrooms)}")
    print(f"  Subjects       : {len(subjects)}")
    print(f"  Students       : {len(students)}")
    print(f"  Attendance Rows: {len(attendance_rows)} (Present={present_n}, Late={late_n}, Absent={absent_n}, Excused={excused_n})")


if __name__ == "__main__":
    main()
