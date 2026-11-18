
import json
import os
import uuid
import urllib.error
import urllib.request

from django.shortcuts import get_object_or_404

from rest_framework import generics, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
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
# 4. CONNEXION DE DJANGO A FASTAPI
# ==========================================

class AgentChatAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):

        question = request.data.get("question")

        if not isinstance(question, str) or not question.strip():
            return Response(
                {"error": "La question est obligatoire."},
                status=status.HTTP_400_BAD_REQUEST
            )

        question = question.strip()

        # Vérifier la conversation existante si un session_id est fourni
        raw_session_id = request.data.get("session_id")
        session = None

        if raw_session_id:
            try:
                session_uuid = uuid.UUID(str(raw_session_id))
            except (ValueError, TypeError, AttributeError):
                return Response(
                    {"error": "Identifiant de conversation invalide."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            session = ChatSession.objects.filter(
                session_id=session_uuid,
                user=request.user
            ).first()

            if session is None:
                return Response(
                    {"error": "Conversation introuvable."},
                    status=status.HTTP_404_NOT_FOUND
                )

        # Appeler le service FastAPI
        agent_url = os.getenv(
            "AGENT_SERVICE_URL",
            "http://127.0.0.1:8000"
        ).rstrip("/") + "/agent/chat"

        payload = json.dumps({
            "question": question
        }).encode("utf-8")

        agent_request = urllib.request.Request(
            agent_url,
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST"
        )

        try:
            with urllib.request.urlopen(
                agent_request,
                timeout=60
            ) as response:
                agent_result = json.loads(
                    response.read().decode("utf-8")
                )

            answer = agent_result.get("answer")

            if not isinstance(answer, str) or not answer.strip():
                return Response(
                    {"error": "Le service agent a retourné une réponse invalide."},
                    status=status.HTTP_502_BAD_GATEWAY
                )

        except (urllib.error.URLError, TimeoutError):
            return Response(
                {"error": "Impossible de contacter le service FastAPI."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        except (json.JSONDecodeError, TypeError, KeyError):
            return Response(
                {"error": "Réponse invalide du service agent."},
                status=status.HTTP_502_BAD_GATEWAY
            )

        # Créer une nouvelle conversation si nécessaire
        if session is None:
            session = ChatSession.objects.create(
                user=request.user,
                title=question[:60]
            )

        # Enregistrer les deux messages dans PostgreSQL
        ChatMessage.objects.create(
            session=session,
            role=ChatMessage.Role.USER,
            content=question
        )

        ChatMessage.objects.create(
            session=session,
            role=ChatMessage.Role.ASSISTANT,
            content=answer
        )

        session.save(update_fields=["updated_at"])

        return Response(
            {
                "session_id": str(session.session_id),
                "question": question,
                "answer": answer
            },
            status=status.HTTP_200_OK
        )


# ==========================================
# 5. GESTION DES FICHIERS IMPORTES
# ==========================================

class UploadedFileListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = UploadedFileSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return UploadedFile.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class UploadedFileDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = UploadedFileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return UploadedFile.objects.filter(user=self.request.user)


# ==========================================
# 6. GESTION DES QUIZ GENERES
# ==========================================

class GeneratedQuizListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = GeneratedQuizSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GeneratedQuiz.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class GeneratedQuizDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = GeneratedQuizSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GeneratedQuiz.objects.filter(user=self.request.user)



# ==========================================
# 7. GESTION DES MINDMAPS GENERES
# ==========================================

class GeneratedMindMapListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = GeneratedMindMapSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GeneratedMindMap.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class GeneratedMindMapDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = GeneratedMindMapSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return GeneratedMindMap.objects.filter(user=self.request.user)
