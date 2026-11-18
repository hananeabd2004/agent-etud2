
from django.shortcuts import get_object_or_404

from rest_framework import generics, permissions
from rest_framework.parsers import MultiPartParser, FormParser

from .models import (
    Task,
    ChatSession,
    ChatMessage,
    UploadedFile,
    GeneratedQuiz,
    GeneratedMindMap,
)

from .serializers import (
    TaskSerializer,
    ChatSessionSerializer,
    ChatMessageSerializer,
    UploadedFileSerializer,
    GeneratedQuizSerializer,
    GeneratedMindMapSerializer,
)


# ==========================================
# 1. GESTION DES TACHES
# ==========================================

class TaskListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TaskDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)


# ==========================================
# 2. GESTION DES CONVERSATIONS
# ==========================================

class ChatSessionListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = ChatSessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ChatSessionDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = ChatSessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)


# ==========================================
# 3. GESTION DES MESSAGES
# ==========================================

class ChatMessageListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = ChatMessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_session(self):
        return get_object_or_404(
            ChatSession,
            session_id=self.kwargs["session_id"],
            user=self.request.user
        )

    def get_queryset(self):
        session = self.get_session()
        return ChatMessage.objects.filter(session=session)

    def perform_create(self, serializer):
        session = self.get_session()
        serializer.save(session=session)

        session.save(update_fields=["updated_at"])


# ==========================================
# 4. GESTION DES FICHIERS IMPORTES
# ==========================================

class UploadedFileListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = UploadedFileSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return UploadedFile.objects.filter(
            user=self.request.user
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class UploadedFileDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = UploadedFileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UploadedFile.objects.filter(
            user=self.request.user
        )


# ==========================================
# 5. GESTION DES QUIZ GENERES
# ==========================================

class GeneratedQuizListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = GeneratedQuizSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GeneratedQuiz.objects.filter(
            user=self.request.user
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class GeneratedQuizDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = GeneratedQuizSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GeneratedQuiz.objects.filter(
            user=self.request.user
        )


# ==========================================
# 6. GESTION DES MINDMAPS GENERES
# ==========================================

class GeneratedMindMapListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = GeneratedMindMapSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GeneratedMindMap.objects.filter(
            user=self.request.user
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class GeneratedMindMapDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = GeneratedMindMapSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GeneratedMindMap.objects.filter(
            user=self.request.user
        )
