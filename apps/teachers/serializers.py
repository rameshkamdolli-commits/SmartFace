from rest_framework import serializers

from apps.teachers.models import Teacher


class TeacherSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source="user.username", read_only=True)

    class Meta:
        model = Teacher
        fields = [
            "id",
            "username",
            "employee_id",
            "full_name",
            "email",
            "phone_number",
            "department",
            "designation",
            "joining_date",
            "is_active",
        ]
