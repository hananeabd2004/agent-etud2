
from rest_framework import generics, permissions

from .models import Task, ChatSession, ChatMessage
from .serializers import (
    TaskSerializer,
    ChatSessionSerializer,
    ChatMessageSerializer,
)


# ==========================================
# 1. GESTION DES TACHES
# ==========================================

class TaskListCreateAPIView(generics.ListCreateAPIView):
    """
    Afficher les tâches de l'utilisateur connecté
    et créer une nouvelle tâche.
    """

    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class TaskDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    Consulter, modifier ou supprimer une tâche.
    """

    serializer_class = TaskSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)


# ==========================================
# 2. GESTION DES CONVERSATIONS
# ==========================================

class ChatSessionListCreateAPIView(generics.ListCreateAPIView):
    """
    Afficher les conversations de l'utilisateur
    et créer une nouvelle conversation.
    """

    serializer_class = ChatSessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class ChatSessionDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """
    Consulter, modifier ou supprimer une conversation.
    """

    serializer_class = ChatSessionSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return ChatSession.objects.filter(user=self.request.user)


# ==========================================
# 3. GESTION DES MESSAGES
# ==========================================

class ChatMessageListCreateAPIView(generics.ListCreateAPIView):
    """
    Afficher les messages d'une conversation
    et ajouter un nouveau message.
    """

    serializer_class = ChatMessageSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_session(self):
        return generics.get_object_or_404(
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

        # Mettre à jour la date de dernière activité
        session.save(update_fields=["updated_at"])
