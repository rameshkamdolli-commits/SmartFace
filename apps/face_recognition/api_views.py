from datetime import timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import AuditLog, SystemSetting, log_audit
from apps.accounts.permissions import (
    IsAdminOrTeacher,
    teacher_can_access_classroom,
)
from apps.attendance.models import AttendanceRecord, AttendanceSession
from apps.face_recognition.engine import (
    FaceEngineError,
    FaceValidationError,
    decode_image_data_url,
    deserialize_embedding,
    detect_and_extract_all,
    detect_and_extract_single,
    find_best_match,
    models_available,
    serialize_embedding,
)
from apps.face_recognition.models import FaceEmbedding
from apps.face_recognition.serializers import (
    FaceEnrollRequestSerializer,
    FaceRecognizeRequestSerializer,
)
from apps.students.models import Student


class ModelStatusAPIView(APIView):
    """Check whether pretrained YuNet + SFace ONNX models are installed."""

    permission_classes = [IsAdminOrTeacher]

    @extend_schema(responses={200: dict})
    def get(self, request):
        cfg = SystemSetting.get_solo()
        return Response(
            {
                "success": True,
                "models": models_available(),
                "settings": {
                    "cosine_threshold": cfg.cosine_threshold,
                    "min_captures": cfg.min_face_captures,
                    "max_captures": cfg.max_face_captures,
                    "retention_days": cfg.embedding_retention_days,
                },
            }
        )


class FaceEnrollAPIView(APIView):
    """
    Validate a single webcam capture, check quality & duplicate identity,
    and persist its 128-D SFace embedding separately from student profile data.
    """

    permission_classes = [IsAdminOrTeacher]
    serializer_class = FaceEnrollRequestSerializer

    def post(self, request):
        serializer = FaceEnrollRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        student = get_object_or_404(Student, pk=serializer.validated_data["student_id"])
        if request.user.role == "TEACHER" and not teacher_can_access_classroom(request.user, student.classroom):
            return Response(
                {"success": False, "message": "Not authorized to enroll students outside your classes."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if not serializer.validated_data["consent"]:
            return Response(
                {
                    "success": False,
                    "code": "CONSENT_REQUIRED",
                    "message": "Explicit student biometric enrollment consent is required.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        cfg = SystemSetting.get_solo()
        replace_existing = serializer.validated_data["replace_existing"]

        try:
            frame = decode_image_data_url(serializer.validated_data["image"])
            detected = detect_and_extract_single(frame)
        except FaceValidationError as exc:
            return Response(
                {"success": False, "code": exc.code, "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except FaceEngineError as exc:
            return Response(
                {"success": False, "code": "MODEL_ERROR", "message": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        # Duplicate identity check against OTHER students' active embeddings
        other_embeddings = FaceEmbedding.objects.select_related("student").filter(
            is_active=True,
            expires_at__gt=timezone.now(),
        ).exclude(student=student)

        candidates = []
        student_lookup = {}
        for item in other_embeddings:
            try:
                vec = deserialize_embedding(item.embedding_data, item.is_encrypted)
                candidates.append((item.student_id, vec))
                student_lookup[item.student_id] = item.student
            except FaceEngineError:
                continue

        if candidates:
            dup_id, dup_score = find_best_match(
                detected.embedding,
                candidates,
                threshold=cfg.duplicate_match_threshold,
            )
            if dup_id is not None:
                matched_student = student_lookup[dup_id]
                return Response(
                    {
                        "success": False,
                        "code": "DUPLICATE_IDENTITY",
                        "message": (
                            f"This face closely matches already enrolled student "
                            f"{matched_student.full_name} ({matched_student.student_id}) "
                            f"[similarity {dup_score:.2f}]. Verify identity before enrolling."
                        ),
                    },
                    status=status.HTTP_409_CONFLICT,
                )

        if replace_existing:
            student.face_embeddings.filter(is_active=True).update(is_active=False)

        active_count = student.active_embedding_count
        if active_count >= cfg.max_face_captures:
            return Response(
                {
                    "success": False,
                    "code": "MAX_CAPTURES_REACHED",
                    "message": (
                        f"Maximum of {cfg.max_face_captures} active captures reached. "
                        "Use 'Re-register' to replace existing embeddings."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        blob, is_encrypted = serialize_embedding(detected.embedding)
        expires_at = timezone.now() + timedelta(days=cfg.embedding_retention_days)
        emb_obj = FaceEmbedding.objects.create(
            student=student,
            embedding_data=blob,
            is_encrypted=is_encrypted,
            embedding_dim=int(detected.embedding.size),
            model_name="SFace-2021dec",
            detection_score=detected.detection_score,
            quality_score=detected.quality_score,
            consented=True,
            captured_by=request.user,
            expires_at=expires_at,
            is_active=True,
        )

        # Record consent timestamp on student profile
        student.biometric_consent = True
        if not student.consent_given_at:
            student.consent_given_at = timezone.now()
            student.consent_recorded_by = request.user
        student.save(update_fields=["biometric_consent", "consent_given_at", "consent_recorded_by", "updated_at"])

        new_count = student.active_embedding_count
        log_audit(
            request,
            action=AuditLog.Action.FACE_REENROLL if replace_existing else AuditLog.Action.FACE_ENROLL,
            target_model="FaceEmbedding",
            target_id=emb_obj.pk,
            description=(
                f"{'Re-enrolled' if replace_existing else 'Enrolled'} face capture #{new_count} "
                f"for {student.full_name} ({student.student_id})."
            ),
        )

        return Response(
            {
                "success": True,
                "message": f"Face capture #{new_count} saved successfully.",
                "active_count": new_count,
                "min_captures": cfg.min_face_captures,
                "max_captures": cfg.max_face_captures,
                "is_encrypted": is_encrypted,
                "detection_score": detected.detection_score,
                "quality_score": detected.quality_score,
                "bbox": list(detected.bbox),
            },
            status=status.HTTP_201_CREATED,
        )


class FaceRecognizeAPIView(APIView):
    """
    Detect faces in a live webcam frame, match against registered students in the
    session's classroom using cosine similarity, and mark attendance idempotently.
    """

    permission_classes = [IsAdminOrTeacher]
    serializer_class = FaceRecognizeRequestSerializer

    def post(self, request):
        serializer = FaceRecognizeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        session = get_object_or_404(
            AttendanceSession.objects.select_related("classroom", "subject"),
            pk=serializer.validated_data["session_id"],
        )
        if request.user.role == "TEACHER" and not teacher_can_access_classroom(request.user, session.classroom):
            return Response(
                {"success": False, "message": "Not authorized for this classroom's session."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if session.is_closed:
            return Response(
                {"success": False, "message": "This attendance session is closed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cfg = SystemSetting.get_solo()
        try:
            frame = decode_image_data_url(serializer.validated_data["image"])
            detected_faces = detect_and_extract_all(frame)
        except FaceValidationError as exc:
            return Response(
                {"success": False, "code": exc.code, "message": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except FaceEngineError as exc:
            return Response(
                {"success": False, "code": "MODEL_ERROR", "message": str(exc)},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        if not detected_faces:
            return Response(
                {
                    "success": True,
                    "faces": [],
                    "message": "No face detected in frame.",
                    "present_count": session.present_count,
                    "total_enrolled": session.total_enrolled,
                }
            )

        # Load only active, non-expired embeddings for active students in THIS classroom
        enrolled_embeddings = FaceEmbedding.objects.select_related("student").filter(
            student__classroom=session.classroom,
            student__status="ACTIVE",
            is_active=True,
            expires_at__gt=timezone.now(),
        )
        candidates = []
        student_map = {}
        for item in enrolled_embeddings:
            try:
                vec = deserialize_embedding(item.embedding_data, item.is_encrypted)
                candidates.append((item.student_id, vec))
                student_map[item.student_id] = item.student
            except FaceEngineError:
                continue

        results = []
        for face in detected_faces:
            match_id, score = find_best_match(
                face.embedding,
                candidates,
                threshold=cfg.cosine_threshold,
            )
            if match_id is None:
                results.append(
                    {
                        "recognized": False,
                        "status": "UNKNOWN",
                        "message": "Unrecognized face — not marked present.",
                        "similarity_score": score,
                        "bbox": list(face.bbox),
                    }
                )
                continue

            student = student_map[match_id]
            record, created = AttendanceRecord.objects.get_or_create(
                session=session,
                student=student,
                defaults={
                    "classroom": session.classroom,
                    "subject": session.subject,
                    "attendance_date": session.session_date,
                    "status": AttendanceRecord.Status.PRESENT,
                    "recognition_method": AttendanceRecord.RecognitionMethod.FACE,
                    "recognition_score": score,
                    "marked_by": request.user,
                    "remarks": f"Auto-marked via SFace (cosine={score:.3f})",
                },
            )
            if created:
                log_audit(
                    request,
                    action=AuditLog.Action.ATTENDANCE_CREATE,
                    target_model="AttendanceRecord",
                    target_id=record.pk,
                    description=(
                        f"Face-recognized {student.full_name} ({student.roll_number}) "
                        f"in {session.classroom.code} / {session.subject.code} (score={score:.3f})."
                    ),
                )
            results.append(
                {
                    "recognized": True,
                    "status": "MARKED" if created else "ALREADY_MARKED",
                    "student_id": student.student_id,
                    "student_name": student.full_name,
                    "roll_number": student.roll_number,
                    "attendance_status": record.status,
                    "similarity_score": score,
                    "already_marked": not created,
                    "bbox": list(face.bbox),
                }
            )

        return Response(
            {
                "success": True,
                "faces": results,
                "threshold": cfg.cosine_threshold,
                "present_count": session.present_count,
                "total_enrolled": session.total_enrolled,
            }
        )
