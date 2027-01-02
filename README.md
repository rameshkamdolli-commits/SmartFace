# SmartFace – AI Face Recognition Attendance Management System

![Python](https://img.shields.io/badge/Python-3.14-blue)
![Django](https://img.shields.io/badge/Django-6.0-092E20)
![DRF](https://img.shields.io/badge/DRF-3.18-red)
![OpenCV](https://img.shields.io/badge/OpenCV-YuNet%20%2B%20SFace-5C3EE8)
![MySQL](https://img.shields.io/badge/MySQL-8.0-4479A1)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3)

A complete, modular, role-based **AI Face Recognition Attendance Management System** for colleges built with Django, Django REST Framework, MySQL, OpenCV (YuNet + SFace deep-learning embeddings), Chart.js, Excel (`openpyxl`), and PDF (`reportlab`).

---

## 1. Project Overview

SmartFace replaces slow, error-prone manual roll calls with a secure, supervised, webcam-powered face recognition attendance system. It provides dedicated portals for **Administrators**, **Teachers**, and **Students**, complete with consent-based biometric storage, audit logs, duplicate-attendance prevention, analytics dashboards, and downloadable Excel/PDF reports.

### Problem Statement
Traditional paper or spreadsheet attendance consumes lecture time, is prone to proxy attendance and transcription errors, and makes generating monthly or low-attendance warning reports tedious.

### Objectives
- Automate classroom attendance using modern pretrained deep-learning face embeddings (not Haar Cascades alone).
- Enforce strict role-based security, teacher class isolation, and student data privacy.
- Guarantee data integrity via database unique constraints, foreign keys, indexes, and audit logging.
- Deliver real-time analytics dashboards and automated Excel/PDF reports calculated strictly from live database records.
- Handle biometric information responsibly with explicit consent, separate storage, optional encryption-at-rest, retention expiry, and permanent deletion.

---

## 2. Key Features

- **Role-Based Dashboards:** Dedicated Admin, Teacher, and Student dashboards with Chart.js visualizations.
- **Student & Faculty Management:** Full CRUD, class/subject assignment, duplicate ID & roll number validation, Excel/CSV bulk import, Excel export, account deactivation.
- **Biometric Face Registration:** Live webcam preview, YuNet detection + 5-landmark alignment, single-face enforcement, blur/lighting quality check, duplicate-identity check, multi-capture (3–5 embeddings), explicit consent, retention expiry, optional Fernet encryption-at-rest, and one-click permanent deletion.
- **Live Face Recognition Attendance:** Real-time browser webcam scanning with bounding box overlays, SFace 128-D cosine similarity matching, configurable threshold (`0.363` recommended), unknown-face rejection, duplicate-attendance prevention per session, live counter, honest anti-spoofing warning, and supervised manual correction.
- **Immutable Audit Trail:** Logs logins, logouts, user changes, face enrollments/deletions, session actions, settings changes, and attendance corrections (with old/new values and reasons).
- **Reporting & Exports:** Daily, weekly, monthly, class-wise, subject-wise, student-wise, and custom date-range reports with low-attendance alerts (`<75%` configurable), styled Excel (`.xlsx`) and PDF (`.pdf`) downloads.
- **REST API & OpenAPI Docs:** Complete DRF API (`/api/v1/...`) with session auth, permissions, filtering, pagination, consistent JSON errors, and interactive Swagger UI at `/api/docs/`.

---

## 3. Technology Stack & Python 3.14 Compatibility

| Layer | Technology | Python 3.14 Windows Status |
|---|---|---|
| Frontend | HTML5, CSS3, JavaScript, Bootstrap 5.3, Bootstrap Icons, Chart.js 4 | Browser-based |
| Backend | Python 3.14, Django 6.0, Django REST Framework 3.18, `django-filter` | Native wheel / supported |
| Database | MySQL 8.0 + `PyMySQL` (pure Python drop-in) | Works without C++ Build Tools |
| AI / CV | OpenCV (`cv2.FaceDetectorYN` YuNet + `cv2.FaceRecognizerSF` SFace), NumPy 2.x, Pillow | `cp37-abi3` / `cp314` wheels |
| Reports | `openpyxl` (Excel), `reportlab` (PDF) | Native pure-Python |
| API Docs | `drf-spectacular` (OpenAPI 3 / Swagger / ReDoc) | Native pure-Python |
| Security | `cryptography` (optional Fernet encryption-at-rest for embeddings) | `cp311-abi3` wheel |

> **Why YuNet + SFace instead of `dlib`/`face_recognition` or `mysqlclient`?**
> On Windows with Python 3.14, `dlib` requires CMake + MSVC C++ Build Tools + Boost, and `mysqlclient` requires MariaDB Connector/C headers to compile from source. Using **PyMySQL** (pure Python) and **OpenCV Zoo YuNet + SFace ONNX** gives you genuine deep-learning 128-D face recognition embeddings (~99.6% LFW accuracy) with zero C++ compilation issues.

---

## 4. System Architecture

```mermaid
flowchart LR
    B["Browser (Bootstrap 5 + JS + Webcam + Chart.js)"] -->|HTTPS / CSRF + Session| D["Django 6 + DRF Backend"]
    D --> AUTH["accounts (User, Roles, AuditLog, Settings)"]
    D --> ACAD["academics / students / teachers"]
    D --> AI["face_recognition (OpenCV YuNet + SFace)"]
    D --> ATT["attendance (Sessions & Records)"]
    D --> REP["reports (openpyxl + reportlab)"]
    AI --> MODELS["models_ai/*.onnx"]
    AUTH --> DB[("MySQL 8.0 Database")]
    ACAD --> DB
    AI --> DB
    ATT --> DB
    REP --> DB
```

---

## 5. Database ER Diagram

```mermaid
erDiagram
    USER ||--o| TEACHER : "has profile"
    USER ||--o| STUDENT : "has profile"
    USER ||--o{ AUDIT_LOG : "performs"
    ACADEMIC_YEAR ||--o{ CLASSROOM : "contains"
    TEACHER ||--o{ CLASSROOM : "class teacher"
    TEACHER ||--o{ SUBJECT : "teaches"
    CLASSROOM ||--o{ SUBJECT : "offers"
    CLASSROOM ||--o{ STUDENT : "enrolls"
    STUDENT ||--o{ STUDENT_ENROLLMENT : "history"
    STUDENT ||--o{ FACE_EMBEDDING : "stores vectors"
    CLASSROOM ||--o{ ATTENDANCE_SESSION : "hosts"
    SUBJECT ||--o{ ATTENDANCE_SESSION : "covers"
    ATTENDANCE_SESSION ||--o{ ATTENDANCE_RECORD : "records"
    STUDENT ||--o{ ATTENDANCE_RECORD : "receives"
```

### Core Tables
- `sf_users`, `sf_audit_logs`, `sf_system_settings`
- `sf_academic_years`, `sf_classrooms`, `sf_subjects`
- `sf_teachers`, `sf_students`, `sf_student_enrollments`
- `sf_face_embeddings` *(stored separately from student profile data)*
- `sf_attendance_sessions`, `sf_attendance_records` *(unique constraint on `(session, student)`)*

---

## 6. Windows PowerShell Installation & Setup Guide

### Step 1: Open Project Folder in VS Code / PowerShell
```powershell
cd C:\Users\Ramesh\.gemini\antigravity\scratch\SmartFace
```

### Step 2: Create & Activate Virtual Environment
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
*(If PowerShell blocks script execution, run: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`)*

### Step 3: Install Dependencies
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Install & Start MySQL 8.0 (if not already installed)
1. Download **MySQL Installer for Windows** from https://dev.mysql.com/downloads/installer/
2. Install **MySQL Server 8.0** and set a strong `root` password.
3. Ensure the `MySQL80` Windows service is running (`services.msc`).

### Step 5: Configure `.env`
```powershell
Copy-Item .env.example .env
notepad .env
```
Set a strong random `SECRET_KEY` (generate via `python -c "import secrets; print(secrets.token_urlsafe(50))"`), and update `DB_NAME`, `DB_USER`, and `DB_PASSWORD`.

*(Optional biometric encryption-at-rest)*: Generate a Fernet key and paste it into `SMARTFACE_BIOMETRIC_ENCRYPTION_KEY`:
```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

### Step 6: Create the MySQL Database & Application User
Either run the automated helper:
```powershell
python scripts/setup_database.py
```
Or run manually in MySQL (`"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p`):
```sql
CREATE DATABASE smartface_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'smartface_user'@'localhost' IDENTIFIED BY 'YOUR_STRONG_PASSWORD';
CREATE USER 'smartface_user'@'127.0.0.1' IDENTIFIED BY 'YOUR_STRONG_PASSWORD';
GRANT ALL PRIVILEGES ON smartface_db.* TO 'smartface_user'@'localhost';
GRANT ALL PRIVILEGES ON smartface_db.* TO 'smartface_user'@'127.0.0.1';
FLUSH PRIVILEGES;
```

### Step 7: Download AI Face Models (YuNet + SFace)
```powershell
python scripts/download_models.py
```

### Step 8: Run Database Migrations & Create Admin Account
```powershell
python manage.py migrate
python scripts/create_admin.py
```

### Step 9: Start the Development Server
```powershell
python manage.py runserver
```
Open your browser to:
- **Application:** http://127.0.0.1:8000/
- **Swagger API Docs:** http://127.0.0.1:8000/api/docs/
- **ReDoc API Docs:** http://127.0.0.1:8000/api/redoc/
- **Django Admin:** http://127.0.0.1:8000/django-admin/

---

## 7. Testing Webcam Functionality

1. Sign in as Admin or Teacher and create:
   - An **Academic Year** (`2026-2027`)
   - A **Classroom** (`BCA-6A`)
   - A **Teacher** and a **Subject** assigned to that classroom
   - A **Student** inside `BCA-6A`
2. Navigate to **Face Registration**, click **Register** next to the student.
3. Check the **Explicit Biometric Consent** checkbox, click **Start Webcam** (allow camera access in Chrome/Edge), and capture **3–5 angles** of the student's face.
4. Navigate to **Start Live Attendance**, select `BCA-6A` and the subject, click **Start Live AI Attendance**.
5. Click **Start Recognition** — the student is detected, matched via SFace cosine similarity, boxed in green, and automatically marked **Present** exactly once!

---

## 8. REST API Endpoints Overview

| Method / Route | Purpose | Permission |
|---|---|---|
| `POST /api/v1/auth/login/` | Authenticate & create session | Public |
| `POST /api/v1/auth/logout/` | End session & log audit | Authenticated |
| `GET /api/v1/auth/me/` | Current user profile | Authenticated |
| `CRUD /api/v1/auth/users/` | Manage accounts & roles | Admin |
| `GET/PUT /api/v1/auth/settings/` | System & AI threshold settings | Admin |
| `GET /api/v1/auth/audit-logs/` | Immutable audit trail | Admin |
| `CRUD /api/v1/academics/{years,classrooms,subjects}/` | Academic hierarchy | Admin (write) / Teacher (read) |
| `CRUD /api/v1/teachers/` | Faculty profiles | Admin (write) / Teacher (read) |
| `CRUD /api/v1/students/` | Student CRUD, search, filter | Admin (write) / Teacher (scoped read) |
| `GET /api/v1/face/status/` | ONNX model availability | Admin / Teacher |
| `POST /api/v1/face/enroll/` | Quality-checked face embedding enrollment | Admin / Teacher |
| `POST /api/v1/face/recognize/` | Live frame recognition + attendance mark | Admin / Teacher |
| `CRUD /api/v1/attendance/sessions/` | Attendance sessions | Admin / Teacher |
| `CRUD /api/v1/attendance/records/` | Attendance records (student sees own only) | Role-scoped |
| `GET /api/v1/reports/summary/` | Filtered JSON attendance report | Admin / Teacher |
| `GET /api/v1/dashboard/admin/charts/` | Admin Chart.js datasets | Admin |
| `GET /api/v1/dashboard/student/charts/` | Student Chart.js datasets | Student |

---

## 9. Running Automated Tests

```powershell
# Using SQLite for fast isolated unit testing (no MySQL required):
$env:DB_ENGINE="sqlite"
python manage.py test tests --verbosity=2
```

Tests verify login & audit logging, role permissions & teacher/student isolation, student duplicate roll prevention, attendance duplicate prevention, percentage formula, manual correction audit trails, Excel & PDF exports, cosine similarity matching, unknown face rejection, consent validation, and optional Fernet embedding encryption roundtrips.

---

## 10. Known Limitations & Responsible AI Notice

1. **Anti-Spoofing / Liveness:** Single-frame RGB face recognition does not guarantee protection against printed photo or phone-screen presentation attacks. **Always require teacher supervision** and manual override capability.
2. **Lighting & Occlusion:** Extreme backlighting, heavy blur, or masks/sunglasses reduce cosine similarity scores and may require manual attendance marking.
3. **False Match / False Reject Trade-off:** Cosine similarity threshold (`0.363` default) should be tuned per environment; raising it reduces false accepts at the cost of occasional false rejects.
4. **Biometric Data Protection:** Embeddings are mathematical feature vectors, *not* cryptographic hashes. Enable `SMARTFACE_BIOMETRIC_ENCRYPTION_KEY` in production for Fernet encryption-at-rest, serve behind HTTPS, and honor retention expiry & deletion requests.

---

## 11. Screenshots *(Add after running locally)*

- `[Login Page]`
- `[Admin Dashboard with Chart.js Analytics]`
- `[Face Registration Webcam Capture]`
- `[Live Face Recognition Attendance]`
- `[Attendance Reports & PDF/Excel Export]`
- `[Student Attendance Dashboard]`

---

## 12. Future Enhancements

- Multi-frame blink/head-pose challenge or dedicated PAD (Presentation Attack Detection) ONNX model.
- Automated email/SMS alerts for students dropping below the attendance threshold.
- Scheduled Celery/cron job to purge expired `FaceEmbedding` records automatically.
- Mobile PWA / tablet kiosk mode for classroom entrances.
- JWT token authentication alongside sessions for a companion Flutter/React Native app.
