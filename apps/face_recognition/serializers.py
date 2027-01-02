from rest_framework import serializers


class FaceEnrollRequestSerializer(serializers.Serializer):
    student_id = serializers.IntegerField()
    image = serializers.CharField(help_text="Base64-encoded image data URL captured from webcam.")
    consent = serializers.BooleanField()
    replace_existing = serializers.BooleanField(default=False)


class FaceRecognizeRequestSerializer(serializers.Serializer):
    session_id = serializers.IntegerField()
    image = serializers.CharField(help_text="Base64-encoded image data URL captured from webcam.")
