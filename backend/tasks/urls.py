
from django.urls import path

from .views import (
    TaskListCreateAPIView,
    TaskDetailAPIView,
    ChatSessionListCreateAPIView,
    ChatSessionDetailAPIView,
    ChatMessageListCreateAPIView,
    AgentChatAPIView,
    AgentQuizAPIView,
    UploadedFileListCreateAPIView,
    UploadedFileDetailAPIView,
    GeneratedQuizListCreateAPIView,
    GeneratedQuizDetailAPIView,
    GeneratedMindMapListCreateAPIView,
    GeneratedMindMapDetailAPIView,
    AgentQuizFileAPIView,
)

urlpatterns = [
    # Tâches
    path("tasks/", TaskListCreateAPIView.as_view(), name="task-list-create"),
    path("tasks/<int:pk>/", TaskDetailAPIView.as_view(), name="task-detail"),

    # Conversations
    path("conversations/", ChatSessionListCreateAPIView.as_view(), name="conversation-list-create"),
    path("conversations/<int:pk>/", ChatSessionDetailAPIView.as_view(), name="conversation-detail"),
    path(
        "conversations/<uuid:session_id>/messages/",
        ChatMessageListCreateAPIView.as_view(),
        name="message-list-create"
    ),

    # Agent IA
    path("agent/chat/", AgentChatAPIView.as_view(), name="agent-chat"),
    path("agent/quiz/", AgentQuizAPIView.as_view(), name="agent-quiz"),
    path("agent/quiz/file/", AgentQuizFileAPIView.as_view(), name="agent-quiz-file"),

    # Fichiers importés
    path("files/", UploadedFileListCreateAPIView.as_view(), name="file-list-create"),
    path("files/<int:pk>/", UploadedFileDetailAPIView.as_view(), name="file-detail"),

    # Quiz générés
    path("quizzes/", GeneratedQuizListCreateAPIView.as_view(), name="quiz-list-create"),
    path("quizzes/<int:pk>/", GeneratedQuizDetailAPIView.as_view(), name="quiz-detail"),

    # Mindmaps générées
    path("mindmaps/", GeneratedMindMapListCreateAPIView.as_view(), name="mindmap-list-create"),
    path("mindmaps/<int:pk>/", GeneratedMindMapDetailAPIView.as_view(), name="mindmap-detail"),
]
