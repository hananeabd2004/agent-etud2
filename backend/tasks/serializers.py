
from rest_framework import serializers

from .models import Task, ChatSession, ChatMessage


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
