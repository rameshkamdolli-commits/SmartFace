from rest_framework import serializers

from apps.students.models import Student


class StudentSerializer(serializers.ModelSerializer):
    classroom_code = serializers.CharField(source="classroom.code", read_only=True)
    academic_year_name = serializers.CharField(source="academic_year.name", read_only=True)
    is_face_registered = serializers.BooleanField(read_only=True)
    active_embedding_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Student
        fields = [
            "id",
            "student_id",
            "full_name",
            "roll_number",
            "email",
            "phone_number",
            "classroom",
            "classroom_code",
            "department",
            "academic_year",
            "academic_year_name",
            "profile_photo",
            "status",
            "biometric_consent",
            "is_face_registered",
            "active_embedding_count",
            "created_at",
        ]
        read_only_fields = ["id", "created_at", "is_face_registered", "active_embedding_count"]

    def validate(self, attrs):
        classroom = attrs.get("classroom") or getattr(self.instance, "classroom", None)
        roll_number = attrs.get("roll_number") or getattr(self.instance, "roll_number", None)
        if classroom and roll_number:
            qs = Student.objects.filter(classroom=classroom, roll_number=roll_number)
            if self.instance:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {"roll_number": f"Roll number '{roll_number}' already exists in {classroom.code}."}
                )
        return attrs
