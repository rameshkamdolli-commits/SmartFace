from rest_framework import serializers

from apps.academics.models import AcademicYear, Classroom, Subject


class AcademicYearSerializer(serializers.ModelSerializer):
    class Meta:
        model = AcademicYear
        fields = ["id", "name", "start_date", "end_date", "is_current", "is_active"]


class ClassroomSerializer(serializers.ModelSerializer):
    academic_year_name = serializers.CharField(source="academic_year.name", read_only=True)
    class_teacher_name = serializers.CharField(source="class_teacher.full_name", read_only=True, default="")
    student_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Classroom
        fields = [
            "id",
            "name",
            "code",
            "department",
            "semester",
            "section",
            "academic_year",
            "academic_year_name",
            "class_teacher",
            "class_teacher_name",
            "student_count",
            "is_active",
        ]


class SubjectSerializer(serializers.ModelSerializer):
    classroom_code = serializers.CharField(source="classroom.code", read_only=True)
    teacher_name = serializers.CharField(source="teacher.full_name", read_only=True, default="")

    class Meta:
        model = Subject
        fields = [
            "id",
            "name",
            "code",
            "classroom",
            "classroom_code",
            "teacher",
            "teacher_name",
            "credits",
            "is_active",
        ]
