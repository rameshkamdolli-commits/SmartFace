"""Excel (openpyxl) and PDF (reportlab) exporters for SmartFace attendance reports."""
from __future__ import annotations

import io

from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


NAVY_HEX = "0F2B5B"
LIGHT_BG_HEX = "F1F5F9"
RED_TEXT_HEX = "B91C1C"
GREEN_TEXT_HEX = "15803D"


def export_report_excel(report_data: dict, title: str, subtitle: str, filename: str = "attendance_report.xlsx") -> HttpResponse:
    wb = Workbook()

    # Sheet 1: Student Summary
    ws_sum = wb.active
    ws_sum.title = "Student Summary"
    ws_sum.merge_cells("A1:I1")
    ws_sum["A1"] = title
    ws_sum["A1"].font = Font(size=15, bold=True, color="FFFFFF")
    ws_sum["A1"].fill = PatternFill(start_color=NAVY_HEX, end_color=NAVY_HEX, fill_type="solid")
    ws_sum["A1"].alignment = Alignment(horizontal="left", vertical="center")
    ws_sum.row_dimensions[1].height = 28

    ws_sum.merge_cells("A2:I2")
    ws_sum["A2"] = f"{subtitle} | Generated: {timezone.localtime():%Y-%m-%d %H:%M}"
    ws_sum["A2"].font = Font(size=10, italic=True, color="334155")
    ws_sum.append([])

    sum_headers = ["Student ID", "Roll No", "Student Name", "Class", "Total", "Present", "Late", "Absent", "Percentage (%)"]
    ws_sum.append(sum_headers)
    header_fill = PatternFill(start_color=NAVY_HEX, end_color=NAVY_HEX, fill_type="solid")
    for cell in ws_sum[4]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")

    alt_fill = PatternFill(start_color=LIGHT_BG_HEX, end_color=LIGHT_BG_HEX, fill_type="solid")
    for idx, row in enumerate(report_data["student_summary"], start=5):
        ws_sum.append([
            row["student_id"],
            row["roll_number"],
            row["full_name"],
            row["classroom_code"],
            row["total"],
            row["present"],
            row["late"],
            row["absent"],
            row["percentage"],
        ])
        if idx % 2 == 0:
            for c in ws_sum[idx]:
                c.fill = alt_fill
        pct_cell = ws_sum.cell(row=idx, column=9)
        pct_cell.font = Font(bold=True, color=RED_TEXT_HEX if row["is_low"] else GREEN_TEXT_HEX)

    for col_idx, col in enumerate(ws_sum.columns, start=1):
        max_len = max((len(str(c.value or "")) for c in col), default=10)
        ws_sum.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 36)

    # Sheet 2: Detailed Attendance Records
    ws_det = wb.create_sheet(title="Detailed Records")
    det_headers = [
        "Date",
        "Class",
        "Subject Code",
        "Student ID",
        "Roll No",
        "Student Name",
        "Status",
        "Method",
        "Similarity Score",
        "Remarks",
    ]
    ws_det.append(det_headers)
    for cell in ws_det[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill

    for r in report_data["records"][:5000]:
        ws_det.append([
            r.attendance_date.isoformat(),
            r.classroom.code,
            r.subject.code,
            r.student.student_id,
            r.student.roll_number,
            r.student.full_name,
            r.get_status_display(),
            r.get_recognition_method_display(),
            round(r.recognition_score, 3) if r.recognition_score is not None else "",
            r.remarks,
        ])

    for col_idx, col in enumerate(ws_det.columns, start=1):
        max_len = max((len(str(c.value or "")) for c in col), default=10)
        ws_det.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 36)

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


def export_report_pdf(report_data: dict, title: str, subtitle: str, filename: str = "attendance_report.pdf") -> HttpResponse:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        leftMargin=0.45 * inch,
        rightMargin=0.45 * inch,
        topMargin=0.45 * inch,
        bottomMargin=0.45 * inch,
    )
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0F2B5B")
    slate = colors.HexColor("#334155")
    light_bg = colors.HexColor("#F1F5F9")

    title_style = ParagraphStyle("SFTitle", parent=styles["Heading1"], textColor=colors.white, fontSize=16, spaceAfter=2)
    sub_style = ParagraphStyle("SFSub", parent=styles["Normal"], textColor=colors.HexColor("#CBD5E1"), fontSize=9)
    section_style = ParagraphStyle("SFSec", parent=styles["Heading2"], textColor=navy, fontSize=12, spaceBefore=10, spaceAfter=6)

    elements = []
    # Header banner
    banner = Table(
        [[Paragraph(title, title_style)], [Paragraph(f"{subtitle} &nbsp;|&nbsp; Generated: {timezone.localtime():%Y-%m-%d %H:%M}", sub_style)]],
        colWidths=[10.7 * inch],
    )
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), navy),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
    ]))
    elements.append(banner)
    elements.append(Spacer(1, 10))

    # Summary KPI row
    s = report_data["summary"]
    kpi_data = [
        ["Total Entries", "Present", "Late", "Absent", "Excused", "Overall Attendance %", "Warning Threshold"],
        [
            str(s["total"]),
            str(s["present"]),
            str(s["late"]),
            str(s["absent"]),
            str(s["excused"]),
            f"{s['percentage']:.2f}%",
            f"{s['warning_threshold']:.0f}%",
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[1.52 * inch] * 7)
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
        ("TEXTCOLOR", (0, 0), (-1, 0), navy),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 1), (-1, 1), 11),
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(kpi_table)

    # Student Summary Table
    elements.append(Paragraph("Student-Wise Attendance Summary", section_style))
    sum_rows = [["Student ID", "Roll", "Student Name", "Class", "Total", "Present", "Late", "Absent", "Attendance %", "Status"]]
    for row in report_data["student_summary"][:200]:
        sum_rows.append([
            row["student_id"],
            row["roll_number"],
            row["full_name"][:32],
            row["classroom_code"],
            str(row["total"]),
            str(row["present"]),
            str(row["late"]),
            str(row["absent"]),
            f"{row['percentage']:.1f}%",
            "LOW" if row["is_low"] else "OK",
        ])
    if len(sum_rows) == 1:
        sum_rows.append(["No records found for selected filters.", "", "", "", "", "", "", "", "", ""])

    st_table = Table(
        sum_rows,
        colWidths=[1.2 * inch, 0.7 * inch, 2.5 * inch, 1.1 * inch, 0.8 * inch, 0.85 * inch, 0.75 * inch, 0.85 * inch, 1.1 * inch, 0.85 * inch],
        repeatRows=1,
    )
    st_style = [
        ("BACKGROUND", (0, 0), (-1, 0), navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (4, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, light_bg]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    for idx, row in enumerate(report_data["student_summary"][:200], start=1):
        if row["is_low"]:
            st_style.append(("TEXTCOLOR", (8, idx), (9, idx), colors.HexColor("#B91C1C")))
            st_style.append(("FONTNAME", (8, idx), (9, idx), "Helvetica-Bold"))
        else:
            st_style.append(("TEXTCOLOR", (9, idx), (9, idx), colors.HexColor("#15803D")))
    st_table.setStyle(TableStyle(st_style))
    elements.append(st_table)

    elements.append(Spacer(1, 10))
    elements.append(
        Paragraph(
            "Formula: Attendance Percentage = (Present Sessions / Total Conducted Sessions) × 100 | "
            "SmartFace AI Face Recognition Attendance Management System",
            ParagraphStyle("Footer", parent=styles["Normal"], fontSize=8, textColor=slate),
        )
    )

    doc.build(elements)
    buffer.seek(0)
    response = HttpResponse(buffer.getvalue(), content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response
