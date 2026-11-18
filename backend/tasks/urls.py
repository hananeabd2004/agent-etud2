
from django.urls import path

from .views import (
    TaskListCreateAPIView,
    TaskDetailAPIView,
)

urlpatterns = [
    # Liste des tâches et création
    path("tasks/", TaskListCreateAPIView.as_view(), name="task-list-create"),

    # Consultation, modification et suppression
    path("tasks/<int:pk>/", TaskDetailAPIView.as_view(), name="task-detail"),
]
