
from django.urls import path

from .views import (
    TaskListCreateAPIView,
    TaskDetailAPIView,
    ChatSessionListCreateAPIView,
    ChatSessionDetailAPIView,
    ChatMessageListCreateAPIView,
)

urlpatterns = [
    # ==========================================
    # TACHES
    # ==========================================

    path(
        "tasks/",
        TaskListCreateAPIView.as_view(),
        name="task-list-create"
    ),
    path(
        "tasks/<int:pk>/",
        TaskDetailAPIView.as_view(),
        name="task-detail"
    ),

    # ==========================================
    # CONVERSATIONS
    # ==========================================

    path(
        "conversations/",
        ChatSessionListCreateAPIView.as_view(),
        name="conversation-list-create"
    ),
    path(
        "conversations/<int:pk>/",
        ChatSessionDetailAPIView.as_view(),
        name="conversation-detail"
    ),

    # ==========================================
    # MESSAGES
    # ==========================================

    path(
        "conversations/<uuid:session_id>/messages/",
        ChatMessageListCreateAPIView.as_view(),
        name="message-list-create"
    ),
]
