"""
Import the full SmartFace multi-sheet Excel dataset into the configured database
(works with both SQLite and MySQL, and is safely idempotent — re-running won't
duplicate records or overwrite existing admin accounts).

Usage:
    python scripts/seed_from_excel.py
    python scripts/seed_from_excel.py path/to/smartface_full_demo_dataset.xlsx

Demo login passwords created ONLY for newly seeded teacher accounts:
    Set env var SMARTFACE_DEMO_PASSWORD (default: Teacher@123)
"""
from datetime import date, time
import os
from pathlib import Path
import sys

from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from django.db import transaction

from apps.academics.models import AcademicYear, Classroom, Subject
from apps.accounts.models import User
from apps.attendance.models import AttendanceRecord, AttendanceSession
from apps.students.models import Student
from apps.teachers.models import Teacher


def read_sheet_dicts(wb, sheet_name):
    ws = wb[sheet_name]
    headers = [str(c.value or "").strip() for c in ws[1]]
    rows = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if any(v is not None and str(v).strip() != "" for v in row):
            rows.append({headers[i]: ("" if v is None else v) for i, v in enumerate(row)})
    return rows


def main():
    default_path = ROOT / "sample_data" / "smartface_full_demo_dataset.xlsx"
    xlsx_path = Path(sys.argv[1]) if len(sys.argv) > 1 else default_path
    if not xlsx_path.is_file():
        print(f"[ERROR] Excel file not found: {xlsx_path}")
        print("Run first: python scripts/generate_demo_excel.py")
        sys.exit(1)

    demo_teacher_pwd = os.getenv("SMARTFACE_DEMO_PASSWORD", "Teacher@123")
    wb = load_workbook(xlsx_path, data_only=True)

    counts = {
        "years": 0, "teachers": 0, "classrooms": 0,
        "subjects": 0, "students": 0, "sessions": 0, "records": 0,
    }

    with transaction.atomic():
        # 1. Academic Years
        year_map = {}
        for row in read_sheet_dicts(wb, "AcademicYears"):
            name = str(row["name"]).strip()
            yr, created = AcademicYear.objects.get_or_create(
                name=name,
                defaults={
                    "start_date": date.fromisoformat(str(row["start_date"])[:10]),
                    "end_date": date.fromisoformat(str(row["end_date"])[:10]),
                    "is_current": bool(row["is_current"]),
                    "is_active": bool(row["is_active"]),
                },
            )
            year_map[name] = yr
            if created:
                counts["years"] += 1

        # 2. Teachers
        teacher_map = {}
        for row in read_sheet_dicts(wb, "Teachers"):
            emp_id = str(row["employee_id"]).strip()
            username = str(row["username"]).strip()
            email = str(row["email"]).strip()
            full_name = str(row["full_name"]).strip()

            teacher = Teacher.objects.filter(employee_id=emp_id).first()
            if teacher is None:
                user = User.objects.filter(username=username).first()
                if user is None:
                    names = full_name.split(" ", 1)
                    user = User.objects.create_user(
                        username=username,
                        password=demo_teacher_pwd,
                        email=email,
                        first_name=names[0],
                        last_name=names[1] if len(names) > 1 else "",
                        phone_number=str(row["phone_number"]).strip(),
                        role=User.Role.TEACHER,
                    )
                teacher = Teacher.objects.create(
                    user=user,
                    employee_id=emp_id,
                    full_name=full_name,
                    email=email,
                    phone_number=str(row["phone_number"]).strip(),
                    department=str(row["department"]).strip(),
                    designation=str(row["designation"]).strip(),
                    joining_date=date.fromisoformat(str(row["joining_date"])[:10]),
                    is_active=True,
                )
                counts["teachers"] += 1
            teacher_map[emp_id] = teacher

        # 3. Classrooms
        class_map = {}
        for row in read_sheet_dicts(wb, "Classrooms"):
            code = str(row["code"]).strip()
            yr = year_map.get(str(row["academic_year"]).strip()) or AcademicYear.objects.first()
            cls_teacher = teacher_map.get(str(row["class_teacher_emp_id"]).strip())
            cls = Classroom.objects.filter(code__iexact=code).first()
            if cls is None:
                cls = Classroom.objects.create(
                    code=code,
                    name=str(row["name"]).strip(),
                    department=str(row["department"]).strip(),
                    semester=int(row["semester"]),
                    section=str(row["section"]).strip(),
                    academic_year=yr,
                    class_teacher=cls_teacher,
                    is_active=True,
                )
                counts["classrooms"] += 1
            elif cls.class_teacher is None and cls_teacher is not None:
                cls.class_teacher = cls_teacher
                cls.save(update_fields=["class_teacher"])
            class_map[code] = cls

        # 4. Subjects
        subject_map = {}
        for row in read_sheet_dicts(wb, "Subjects"):
            scode = str(row["code"]).strip()
            cls = class_map[str(row["classroom_code"]).strip()]
            teacher = teacher_map.get(str(row["teacher_emp_id"]).strip())
            sub, created = Subject.objects.get_or_create(
                code=scode,
                classroom=cls,
                defaults={
                    "name": str(row["name"]).strip(),
                    "teacher": teacher,
                    "credits": int(row["credits"]),
                    "is_active": True,
                },
            )
            subject_map[(cls.code, scode)] = sub
            if created:
                counts["subjects"] += 1

        # 5. Students (safe against existing student_id, email, or roll conflicts)
        student_map = {}
        for row in read_sheet_dicts(wb, "Students"):
            sid = str(row["student_id"]).strip()
            email = str(row["email"]).strip()
            cls = class_map[str(row["classroom_code"]).strip()]
            roll = str(row["roll_number"]).strip()

            existing = (
                Student.objects.filter(student_id=sid).first()
                or Student.objects.filter(email=email).first()
                or Student.objects.filter(classroom=cls, roll_number=roll).first()
            )
            if existing:
                student_map[sid] = existing
                continue

            st = Student.objects.create(
                student_id=sid,
                full_name=str(row["full_name"]).strip(),
                roll_number=roll,
                email=email,
                phone_number=str(row["phone_number"]).strip(),
                classroom=cls,
                department=str(row["department"]).strip(),
                academic_year=cls.academic_year,
                status=Student.Status.ACTIVE,
            )
            student_map[sid] = st
            counts["students"] += 1

        # 6. Attendance Sessions & Records
        session_cache = {}
        for row in read_sheet_dicts(wb, "AttendanceRecords"):
            cls_code = str(row["classroom_code"]).strip()
            sub_code = str(row["subject_code"]).strip()
            cls = class_map.get(cls_code)
            sub = subject_map.get((cls_code, sub_code))
            st = student_map.get(str(row["student_id"]).strip())
            if not (cls and sub and st and st.classroom_id == cls.id):
                continue

            s_date = date.fromisoformat(str(row["session_date"])[:10])
            hh, mm = map(int, str(row["start_time"])[:5].split(":"))
            s_time = time(hh, mm)
            s_key = (cls.id, sub.id, s_date, s_time)

            session = session_cache.get(s_key)
            if session is None:
                teacher = teacher_map.get(str(row["teacher_emp_id"]).strip()) or sub.teacher
                session, s_created = AttendanceSession.objects.get_or_create(
                    classroom=cls,
                    subject=sub,
                    session_date=s_date,
                    start_time=s_time,
                    defaults={
                        "academic_year": cls.academic_year,
                        "teacher": teacher,
                        "topic": f"{sub.name} Lecture",
                        "is_closed": True,
                    },
                )
                session_cache[s_key] = session
                if s_created:
                    counts["sessions"] += 1

            raw_score = row["recognition_score"]
            score = float(raw_score) if raw_score not in ("", None) else None
            _, r_created = AttendanceRecord.objects.get_or_create(
                session=session,
                student=st,
                defaults={
                    "classroom": cls,
                    "subject": sub,
                    "attendance_date": s_date,
                    "status": str(row["status"]).strip().upper(),
                    "recognition_method": str(row["recognition_method"]).strip().upper(),
                    "recognition_score": score,
                    "remarks": str(row["remarks"]).strip(),
                },
            )
            if r_created:
                counts["records"] += 1

    print("[DONE] Imported demo dataset from:", xlsx_path)
    for k, v in counts.items():
        print(f"  New {k.capitalize():<11}: {v}")
    print("\nSeeded Teacher Demo Logins (if newly created): username from Teachers sheet / password =", demo_teacher_pwd)


if __name__ == "__main__":
    main()
