from rest_framework import serializers

from apps.attendance.models import AttendanceRecord, AttendanceSession


class AttendanceSessionSerializer(serializers.ModelSerializer):
    classroom_code = serializers.CharField(source="classroom.code", read_only=True)
    subject_code = serializers.CharField(source="subject.code", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    teacher_name = serializers.CharField(source="teacher.full_name", read_only=True, default="")
    present_count = serializers.IntegerField(read_only=True)
    total_enrolled = serializers.IntegerField(read_only=True)

    class Meta:
        model = AttendanceSession
        fields = [
            "id",
            "classroom",
            "classroom_code",
            "subject",
            "subject_code",
            "subject_name",
            "academic_year",
            "teacher",
            "teacher_name",
            "session_date",
            "start_time",
            "end_time",
            "topic",
            "is_closed",
            "present_count",
            "total_enrolled",
            "created_at",
        ]
        read_only_fields = ["id", "academic_year", "created_at", "present_count", "total_enrolled"]


class AttendanceRecordSerializer(serializers.ModelSerializer):
    student_id_code = serializers.CharField(source="student.student_id", read_only=True)
    student_name = serializers.CharField(source="student.full_name", read_only=True)
    roll_number = serializers.CharField(source="student.roll_number", read_only=True)
    classroom_code = serializers.CharField(source="classroom.code", read_only=True)
    subject_code = serializers.CharField(source="subject.code", read_only=True)

    class Meta:
        model = AttendanceRecord
        fields = [
            "id",
            "student",
            "student_id_code",
            "student_name",
            "roll_number",
            "classroom",
            "classroom_code",
            "subject",
            "subject_code",
            "session",
            "attendance_date",
            "status",
            "recognition_method",
            "recognition_score",
            "remarks",
            "timestamp",
        ]
        read_only_fields = ["id", "classroom", "subject", "attendance_date", "timestamp"]

    def validate(self, attrs):
        session = attrs.get("session") or getattr(self.instance, "session", None)
        student = attrs.get("student") or getattr(self.instance, "student", None)
        if session and student and student.classroom_id != session.classroom_id:
            raise serializers.ValidationError({"student": "Student does not belong to this session's classroom."})
        return attrs
