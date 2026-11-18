
from rest_framework import serializers

from .models import (
    Task,
    ChatSession,
    ChatMessage,
    UploadedFile,
    GeneratedQuiz,
    GeneratedMindMap,
)


# ==========================================
# 1. SERIALIZER DES TACHES
# ==========================================

class TaskSerializer(serializers.ModelSerializer):

    class Meta:
        model = Task
        fields = [
            "id",
            "title",
            "description",
            "completed",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "updated_at",
        ]


# ==========================================
# 2. SERIALIZER DES MESSAGES
# ==========================================

class ChatMessageSerializer(serializers.ModelSerializer):

    class Meta:
        model = ChatMessage
        fields = [
            "id",
            "role",
            "content",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
        ]

    def validate_role(self, value):
        if value != ChatMessage.Role.USER:
            raise serializers.ValidationError(
                "Seuls les messages utilisateur peuvent être envoyés par cette API."
            )
        return value


# ==========================================
# 3. SERIALIZER DES CONVERSATIONS
# ==========================================

class ChatSessionSerializer(serializers.ModelSerializer):

    messages = ChatMessageSerializer(many=True, read_only=True)

    class Meta:
        model = ChatSession
        fields = [
            "id",
            "session_id",
            "title",
            "messages",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "session_id",
            "created_at",
            "updated_at",
        ]


# ==========================================
# 4. SERIALIZER DES FICHIERS IMPORTES
# ==========================================

class UploadedFileSerializer(serializers.ModelSerializer):

    class Meta:
        model = UploadedFile
        fields = [
            "id",
            "file",
            "original_name",
            "file_type",
            "session",
            "uploaded_at",
        ]
        read_only_fields = [
            "id",
            "original_name",
            "file_type",
            "uploaded_at",
        ]

    def validate_file(self, value):
        max_size = 10 * 1024 * 1024  # 10 Mo

        if value.size > max_size:
            raise serializers.ValidationError(
                "Le fichier ne doit pas dépasser 10 Mo."
            )

        return value

    def validate_session(self, value):
        request = self.context.get("request")

        if value and request and value.user != request.user:
            raise serializers.ValidationError(
                "Cette conversation ne vous appartient pas."
            )

        return value

    def create(self, validated_data):
        uploaded_file = validated_data["file"]

        validated_data["user"] = self.context["request"].user
        validated_data["original_name"] = uploaded_file.name
        validated_data["file_type"] = uploaded_file.content_type or ""

        return super().create(validated_data)


# ==========================================
# 5. SERIALIZER DES QUIZ GENERES
# ==========================================

class GeneratedQuizSerializer(serializers.ModelSerializer):

    class Meta:
        model = GeneratedQuiz
        fields = [
            "id",
            "title",
            "content",
            "session",
            "source_file",
            "export_file",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "export_file",
        ]

    def validate(self, attrs):
        request = self.context.get("request")

        if request:
            session = attrs.get("session")
            source_file = attrs.get("source_file")

            if session and session.user != request.user:
                raise serializers.ValidationError(
                    "Cette conversation ne vous appartient pas."
                )

            if source_file and source_file.user != request.user:
                raise serializers.ValidationError(
                    "Ce fichier ne vous appartient pas."
                )

        return attrs


# ==========================================
# 6. SERIALIZER DES MINDMAPS GENERES
# ==========================================

class GeneratedMindMapSerializer(serializers.ModelSerializer):

    class Meta:
        model = GeneratedMindMap
        fields = [
            "id",
            "title",
            "content",
            "session",
            "source_file",
            "export_file",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "created_at",
            "export_file",
        ]

    def validate(self, attrs):
        request = self.context.get("request")

        if request:
            session = attrs.get("session")
            source_file = attrs.get("source_file")

            if session and session.user != request.user:
                raise serializers.ValidationError(
                    "Cette conversation ne vous appartient pas."
                )

            if source_file and source_file.user != request.user:
                raise serializers.ValidationError(
                    "Ce fichier ne vous appartient pas."
                )

        return attrs
