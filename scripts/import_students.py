"""
CLI helper to import students from a CSV file into SmartFace.
Usage:
    python scripts/import_students.py path/to/students.csv
"""
import csv
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from apps.academics.models import Classroom
from apps.students.models import Student


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/import_students.py <students.csv>")
        sys.exit(1)

    csv_path = Path(sys.argv[1])
    if not csv_path.is_file():
        print(f"[ERROR] File not found: {csv_path}")
        sys.exit(1)

    created = 0
    skipped = 0
    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        for idx, row in enumerate(csv.DictReader(f), start=2):
            cls_code = (row.get("classroom_code") or "").strip()
            classroom = Classroom.objects.filter(code__iexact=cls_code).first()
            if not classroom:
                print(f"[SKIP] Row {idx}: classroom '{cls_code}' not found.")
                skipped += 1
                continue
            sid = (row.get("student_id") or "").strip()
            if not sid or Student.objects.filter(student_id=sid).exists():
                print(f"[SKIP] Row {idx}: missing or duplicate student_id '{sid}'.")
                skipped += 1
                continue
            Student.objects.create(
                student_id=sid,
                full_name=(row.get("full_name") or "").strip(),
                roll_number=(row.get("roll_number") or "").strip(),
                email=(row.get("email") or "").strip(),
                phone_number=(row.get("phone_number") or "").strip(),
                classroom=classroom,
                department=(row.get("department") or classroom.department).strip(),
                academic_year=classroom.academic_year,
            )
            created += 1
    print(f"[DONE] Created: {created}, Skipped: {skipped}")


if __name__ == "__main__":
    main()
