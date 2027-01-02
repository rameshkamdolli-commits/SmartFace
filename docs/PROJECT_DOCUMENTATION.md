# SmartFace – BCA Final-Year Project Academic & Placement Pack

---

## 1. Project Synopsis

**Title:** SmartFace – AI Face Recognition Attendance Management System

**Abstract:**
SmartFace is a full-stack, web-based college attendance automation platform built with Django, Django REST Framework, MySQL, Bootstrap 5, Chart.js, and OpenCV deep-learning face recognition models (YuNet + SFace). It enables administrators to manage departments, classes, subjects, faculty, and students; enables authorized faculty to register student faces with explicit consent and run live webcam attendance sessions; and gives students transparent, private access to their attendance history, percentages, subject-wise breakdowns, and downloadable reports. Compared to manual roll calls, SmartFace reduces administrative overhead, prevents duplicate or proxy entries through cosine-similarity verification and database unique constraints, logs every sensitive modification in an audit trail, and produces publication-ready Excel and PDF reports.

**Key Deliverables:**
- Role-based web application (Admin, Teacher, Student portals)
- Normalized MySQL 8.0 relational database (11 core entities)
- Modular REST API with OpenAPI/Swagger documentation
- Real deep-learning face detection (YuNet) & 128-D embedding recognizer (SFace)
- Excel (`openpyxl`) and PDF (`reportlab`) report generators
- Automated unit & permission test suite

---

## 2. BCA Final-Year Project Report Outline

1. **Chapter 1: Introduction** — Background, Problem Statement, Objectives, Scope, Organization of Report
2. **Chapter 2: Literature Review & Feasibility Study** — Manual vs RFID vs Biometric Systems, Technical/Economic/Operational Feasibility, Why YuNet + SFace over Haar Cascades
3. **Chapter 3: System Analysis & Requirements** — Functional & Non-Functional Requirements, Hardware/Software Specs, Use Case Diagrams, Data Flow Diagrams (Level 0, 1, 2)
4. **Chapter 4: System Design** — Architecture Diagram, ER Diagram, Data Dictionary (`sf_users` … `sf_attendance_records`), UI Wireframes, Security & Biometric Privacy Architecture
5. **Chapter 5: Implementation** — Tech Stack, Django Apps Breakdown, OpenCV DNN Pipeline (Detection → Alignment → 128-D Embedding → Cosine Similarity), API Documentation, Key Code Snippets
6. **Chapter 6: Testing & Validation** — Unit Testing, Integration Testing, Permission/Privacy Test Cases, Face Matching Threshold Analysis, Test Results Table
7. **Chapter 7: Results & Discussion** — Dashboard Screenshots, Live Recognition Accuracy Observations, Exported Report Samples, Known Limitations (Liveness, Lighting)
8. **Chapter 8: Conclusion & Future Enhancements** — Summary of Achievements, Anti-Spoofing Roadmap, Mobile App & Alerts
9. **References & Appendices** — OpenCV Zoo Documentation, Django/DRF Docs, Installation Manual

---

## 3. Resume Project Description (ATS-Friendly)

> **SmartFace – AI Face Recognition Attendance Management System** | *Python, Django, DRF, MySQL, OpenCV (YuNet/SFace), NumPy, Bootstrap 5, Chart.js*
> - Architected a modular 8-app Django & DRF web application with role-based access control (Admin, Teacher, Student), CSRF/session security, audit logging, and interactive OpenAPI/Swagger docs.
> - Implemented a real-time deep-learning face recognition pipeline using OpenCV DNN YuNet detection, facial landmark alignment, and SFace 128-D L2-normalized embeddings with cosine similarity matching and optional Fernet encryption-at-rest.
> - Designed a normalized MySQL 8.0 schema with unique constraints and indexes preventing duplicate enrollments and attendance records; built Chart.js analytics dashboards and automated Excel/PDF exports (`openpyxl`, `reportlab`).
> - Delivered comprehensive automated tests covering RBAC isolation, student privacy, duplicate prevention, embedding serialization, and attendance percentage formulas.

---

## 4. Interview Explanation Script (60–90 Seconds)

*"For my final-year BCA project, I built **SmartFace**, a full-stack AI attendance management system using Django, Django REST Framework, MySQL, and OpenCV deep-learning models. Instead of using Haar Cascades—which only detect face boxes and can't distinguish identities—I used **YuNet** for landmark-based face detection and alignment, and **SFace** to generate 128-dimensional L2-normalized embeddings. During attendance, each live webcam frame is compared against only the active classroom's registered embeddings using **cosine similarity** against a configurable threshold (0.363 default).*

*On the backend, I designed 11 normalized MySQL tables with unique constraints so a student can never be marked present twice in the same session, and I enforced strict role-based isolation: teachers only access their assigned classes, and students only see their own records. I also addressed biometric privacy responsibly with explicit enrollment consent, storing embeddings in a separate table with optional Fernet encryption-at-rest, retention expiry, permanent deletion, and an immutable audit log for every manual correction."*

---

## 5. Top Viva Questions & Answers

1. **Why did you use YuNet + SFace instead of OpenCV Haar Cascades?**
   *Haar Cascades are classical Viola-Jones detectors that only locate rectangular face regions; they cannot verify identity. YuNet is a lightweight CNN detector that returns 5 facial landmarks (eyes, nose, mouth corners) for geometric alignment, and SFace extracts a discriminative 128-D embedding vector suitable for accurate cosine-similarity identity matching.*
2. **What is a face embedding?**
   *A face embedding is a fixed-length numerical vector (128 floating-point values for SFace) produced by a neural network such that images of the same person have vectors close together in angular space, while different people are far apart.*
3. **Why cosine similarity instead of Euclidean distance?**
   *SFace embeddings are trained with cosine-margin loss on the unit hypersphere. After L2 normalization, cosine similarity equals the dot product (`a · b`) ranging from -1 to 1, making it fast, scale-invariant, and directly aligned with OpenCV's official recommended threshold (`0.363`).*
4. **How do you prevent duplicate attendance records?**
   *Through both application logic (`get_or_create` inside the recognition API) and a **database-level unique constraint** (`uniq_attendance_student_per_session`) on `(session, student)` in MySQL—so even concurrent webcam scans cannot insert duplicates.*
5. **What is the attendance percentage formula used?**
   *`Attendance Percentage = (Present Sessions / Total Conducted Sessions) × 100`. Both `PRESENT` and `LATE` count as attended; students below the configurable warning threshold (default `75%`) automatically receive a low-attendance alert.*
6. **Is your system completely immune to spoofing (photos/videos on a phone)?**
   *No—and I explicitly document that limitation in the UI and README. Single-frame RGB models do not guarantee presentation attack detection (PAD). SmartFace therefore enforces teacher supervision, configurable thresholds, and audit-logged manual override. A future upgrade would add blink/head-pose liveness challenges or a dedicated anti-spoofing ONNX model.*
7. **How do you protect students' biometric privacy?**
   *Explicit enrollment consent is required and timestamped; embeddings are stored separately from profile tables (`sf_face_embeddings`); no raw webcam videos are saved; optional Fernet AES-128-CBC + HMAC encryption-at-rest is supported; embeddings have a configurable retention expiry; access is restricted to authorized Admin/Teacher roles; and one-click permanent deletion is provided.*
8. **Why did you use PyMySQL instead of `mysqlclient` on Windows Python 3.14?**
   *`mysqlclient` is a C extension requiring MariaDB Connector/C headers and Microsoft Visual C++ Build Tools if prebuilt `cp314` wheels aren't available. PyMySQL is a pure-Python MySQL driver that installs cleanly on Python 3.14 Windows while still letting Django use MySQL 8.0 with `utf8mb4` and strict SQL mode.*
9. **How is Role-Based Access Control (RBAC) enforced?**
   *Both at the Django view layer via custom decorators (`@admin_required`, `@teacher_or_admin_required`) and at the DRF API layer via custom permission classes (`IsAdminRole`, `IsAdminOrTeacher`) plus queryset scoping so teachers only see assigned classes and students only see their own records.*
10. **What happens when an attendance record is manually corrected?**
    *The teacher must provide a mandatory reason (`min_length=5`), and the system creates an immutable `AuditLog` entry capturing the actor, timestamp, IP address, old status, new status, and remarks.*
