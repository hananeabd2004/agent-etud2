
from django.urls import path

from .views import (
    TaskListCreateAPIView,
    TaskDetailAPIView,
    ChatSessionListCreateAPIView,
    ChatSessionDetailAPIView,
    ChatMessageListCreateAPIView,
    AgentChatAPIView,
    AgentAGUIAPIView,
    AgentQuizAPIView,
    UploadedFileListCreateAPIView,
    UploadedFileDetailAPIView,
    GeneratedQuizListCreateAPIView,
    GeneratedQuizDetailAPIView,
    GeneratedMindMapListCreateAPIView,
    GeneratedMindMapDetailAPIView,
    AgentQuizFileAPIView,
    AgentMindMapAPIView,
)

from .internal_views import AuthorizeAgentToolAPIView, ExecuteAgentToolAPIView
from .user_views import CurrentUserAPIView


urlpatterns = [
    # Utilisateur connecté
    path("me/", CurrentUserAPIView.as_view(), name="current-user"),

    # Gestion des tâches
    path("tasks/", TaskListCreateAPIView.as_view(), name="task-list-create"),
    path("tasks/<int:pk>/", TaskDetailAPIView.as_view(), name="task-detail"),

    # Gestion des conversations
    path(
        "conversations/",
        ChatSessionListCreateAPIView.as_view(),
        name="conversation-list-create",
    ),
    path(
        "conversations/<int:pk>/",
        ChatSessionDetailAPIView.as_view(),
        name="conversation-detail",
    ),

    # Gestion des messages
    path(
        "conversations/<uuid:session_id>/messages/",
        ChatMessageListCreateAPIView.as_view(),
        name="message-list-create",
    ),

    # Agents IA
    path("agent/chat/", AgentChatAPIView.as_view(), name="agent-chat"),
    path("agent/ag-ui/", AgentAGUIAPIView.as_view(), name="agent-ag-ui"),
    path("agent/quiz/", AgentQuizAPIView.as_view(), name="agent-quiz"),
    path(
        "agent/quiz/file/",
        AgentQuizFileAPIView.as_view(),
        name="agent-quiz-file",
    ),

    path(
        "agent/mindmap/",
        AgentMindMapAPIView.as_view(),
        name="agent-mindmap",
    ),

    # Vérification interne des autorisations des outils IA
    path(
        "agent/internal/authorize-tool/",
        AuthorizeAgentToolAPIView.as_view(),
        name="authorize-agent-tool",
    ),

    path(
        "agent/internal/execute-tool/",
        ExecuteAgentToolAPIView.as_view(),
        name="execute-agent-tool",
    ),

    # Fichiers importés
    path("files/", UploadedFileListCreateAPIView.as_view(), name="file-list-create"),
    path(
        "files/<int:pk>/",
        UploadedFileDetailAPIView.as_view(),
        name="file-detail",
    ),

    # Quiz générés
    path("quizzes/", GeneratedQuizListCreateAPIView.as_view(), name="quiz-list-create"),
    path(
        "quizzes/<int:pk>/",
        GeneratedQuizDetailAPIView.as_view(),
        name="quiz-detail",
    ),

    # Mindmaps générées
    path(
        "mindmaps/",
        GeneratedMindMapListCreateAPIView.as_view(),
        name="mindmap-list-create",
    ),
    path(
        "mindmaps/<int:pk>/",
        GeneratedMindMapDetailAPIView.as_view(),
        name="mindmap-detail",
    ),
]
